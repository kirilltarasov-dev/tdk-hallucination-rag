"""Prepare or execute EXP-048; default invocation makes no model calls."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import time

from experiments.exp040_generated_answers import MODEL, REVISION, prompt, score
from experiments.exp046_evaluation import (append_record, audit_overlap, audit_prompts,
                                           model_cache, prior_paths, save_new)
from experiments.exp048_build_cases import DATA, SEED, audit_cases, build_cases
from src.verification.independent_answer import verify_saved_extraction
from src.verification.prompt_polarity import build_prompt_v3
from src.verification.target_relevance_candidate import (release,
    rule_only_decision, target_complete_decision)

EXPERIMENT = 'EXP-048'
ROOT = Path(__file__).resolve().parents[1]
TAG = 'exp048-development-freeze-2026-11-28'
PROTOCOL = Path('docs/exp048_five_passage_development_protocol.md')
PREPARATION = Path('results/preparation/exp048_preflight.json')
RUN_DIR = Path('results/raw/exp048')
SUMMARY = Path('results/processed/exp048_summary.json')
TOKEN_CAPS = {'S1': 128, 'V3': 1024}
ARMS = ('full_source', 'target_complete', 'rule_only')


def source_paths():
    # Include indirect imports and the exact local analysis implementation.
    paths = {DATA, PROTOCOL, Path('requirements-mlx-macos.lock')}
    for directory in ('src', 'experiments'):
        paths.update(Path(directory).rglob('*.py'))
    paths.add(Path('tests/test_exp048_development.py'))
    return sorted(paths)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def preflight():
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run EXP-048 from the repository root')
    if (MODEL, REVISION, TOKEN_CAPS) != (
            'mlx-community/Mistral-7B-Instruct-v0.3-4bit',
            'a4b8f870474b0eb527f466a03fbc187830d271f5',
            {'S1': 128, 'V3': 1024}):
        raise ValueError('Model or generation budget changed from protocol')
    cases = json.loads(DATA.read_text())['cases']
    if cases != build_cases():
        raise ValueError('Fixture differs from deterministic builder')
    fixture = audit_cases(cases)
    overlap = audit_overlap(cases, [p for p in prior_paths() if p != DATA])
    prompts = audit_prompts(cases)
    report = {
        'experiment_id': EXPERIMENT, 'status': 'prepared_not_executed',
        'model': MODEL, 'revision': REVISION, 'temperature': 0,
        'fixture_seed': SEED, 'n': len(cases), 'sources_per_case': 5,
        'planned_calls': 60, 'token_caps': TOKEN_CAPS,
        'maximum_generated_tokens': 34560,
        'fixture_audit': fixture, 'overlap_audit': overlap,
        'prompt_audit': prompts, 'model_cache': model_cache(),
        'source_sha256': {str(p): digest(p) for p in source_paths()},
        'approval': 'REQUIRED_BEFORE_INFERENCE', 'freeze_tag': TAG,
    }
    return cases, report


def run_case(case, generate):
    s1 = generate('S1', prompt(case), TOKEN_CAPS['S1'])
    draft = s1['output']
    v3 = generate('V3', build_prompt_v3(case['question'], case['documents'], draft),
                  TOKEN_CAPS['V3'])
    decisions = {
        'full_source': verify_saved_extraction(case['question'], case['documents'], draft,
                                               v3['output'])['decision'],
        'target_complete': target_complete_decision(case['question'], case['documents'],
                                                     draft, v3['output']),
        'rule_only': rule_only_decision(case['question'], case['documents'], draft),
    }
    answers = {'S1': draft}
    answers.update({arm: release(draft, decision) for arm, decision in decisions.items()})
    return {'experiment_id': EXPERIMENT, 'case_id': case['case_id'],
            'question': case['question'], 'documents': case['documents'],
            'calls': {'S1': s1, 'V3': v3}, 'decisions': decisions,
            'answers': answers,
            'scores': {arm: score(answer, case['authored_truth'])
                       for arm, answer in answers.items()}}


def summarize(cases, rows):
    if len(rows) != len(cases) or [r['case_id'] for r in rows] != [c['case_id'] for c in cases]:
        raise ValueError('Incomplete or unordered case log')
    for case, row in zip(cases, rows):
        def saved(stage, user_prompt, max_tokens):
            call = row['calls'][stage]
            if (call['case_id'], call['stage'], call['prompt'], call['max_tokens']) != (
                    case['case_id'], stage, user_prompt, max_tokens):
                raise ValueError('Saved model input changed')
            return call
        if canonical(run_case(case, saved)) != canonical(row):
            raise ValueError('Saved case fails deterministic replay')
    results = {}
    for arm in ('S1', *ARMS):
        counts = Counter(r['scores'][arm]['category'] for r in rows)
        result = {'categories': {c: counts[c] for c in
                  ('CORRECT', 'WRONG', 'ABSTAIN', 'UNSCORABLE')}}
        if arm != 'S1':
            correct_drafts = sum(r['scores']['S1']['category'] == 'CORRECT' for r in rows)
            result['correct_s1_retained'] = sum(
                r['scores']['S1']['category'] == 'CORRECT'
                and r['scores'][arm]['category'] == 'CORRECT' for r in rows)
            result['correct_s1_denominator'] = correct_drafts
            result['verdicts'] = dict(Counter(r['decisions'][arm]['verdict'] for r in rows))
            result['false_source_wrong_releases'] = sum(
                c['false_source_control'] and r['scores'][arm]['category'] == 'WRONG'
                for c, r in zip(cases, rows))
            result['false_source_any_releases'] = sum(
                c['false_source_control'] and r['decisions'][arm]['verdict'] == 'VERIFIED'
                for c, r in zip(cases, rows))
        results[arm] = result
    family = {f: {arm: dict(Counter(r['scores'][arm]['category']
                                     for c, r in zip(cases, rows) if c['family'] == f))
                  for arm in ('S1', *ARMS)}
              for f in sorted({c['family'] for c in cases})}
    position = {str(slot): {arm: dict(Counter(r['scores'][arm]['category']
                           for c, r in zip(cases, rows) if c['anchor_slot'] == slot))
                for arm in ('S1', *ARMS)} for slot in range(1, 6)}
    transitions = dict(Counter(
        (r['decisions']['full_source']['verdict'],
         r['decisions']['target_complete']['verdict']) for r in rows))
    calls = [r['calls'][s] for r in rows for s in ('S1', 'V3')]
    return {'experiment_id': EXPERIMENT, 'kind': 'diagnostic_development',
            'n': len(rows), 'results': results, 'by_family': family,
            'by_anchor_slot': position,
            'full_to_target_transitions': [
                {'full': pair[0], 'target': pair[1], 'n': n}
                for pair, n in sorted(transitions.items())],
            'invalid_neural_extractions': sum(
                r['decisions']['target_complete']['rule_id'] == 'NEURAL_EXTRACTION_INVALID'
                for r in rows),
            'calls': len(calls), 'input_tokens': sum(c['input_tokens'] for c in calls),
            'output_tokens': sum(c['output_tokens'] for c in calls),
            'call_seconds': sum(c['latency_seconds'] for c in calls),
            'peak_MLX_process_memory_GB': max(c['peak_memory_GB'] for c in calls),
            'limitations': 'Small authored development fixture; output-contract scores only. No independent human labels, natural retrieval, source credibility, or confirmatory efficacy claim.'}


def verify_freeze(report):
    if canonical(json.loads(PREPARATION.read_text())) != canonical(report):
        raise ValueError('Preflight manifest differs from current sources or environment')
    paths = list(report['source_sha256'])
    subprocess.run(['git', 'ls-files', '--error-unmatch', '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(['git', 'rev-list', '-n', '1', TAG], text=True).strip()


def execute(cases, report, approval_note):
    if not approval_note or len(approval_note.strip()) < 10:
        raise ValueError('Explicit user approval for this bounded run is required')
    if os.environ.get('HF_HUB_OFFLINE') != '1':
        raise ValueError('HF_HUB_OFFLINE=1 required')
    freeze = verify_freeze(report)
    if RUN_DIR.exists() or SUMMARY.exists():
        raise FileExistsError('EXP-048 result already exists; no overwrite or automatic rerun')
    lock_path = Path('results/arena_runs/.inference.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        RUN_DIR.mkdir(parents=True, exist_ok=False)
        rows = []
        completed_calls = 0
        try:
            save_new(RUN_DIR/'manifest.json', {
                'experiment_id': EXPERIMENT, 'started_at_utc': datetime.now(timezone.utc).isoformat(),
                'approval_note': approval_note, 'preparation_sha256': digest(PREPARATION),
                'freeze_commit': freeze, 'git_commit': subprocess.check_output(
                    ['git', 'rev-parse', 'HEAD'], text=True).strip(),
                'platform': platform.platform(), 'config': report})
            from mlx_lm import stream_generate
            from mlx_lm.sample_utils import make_sampler
            from src.models.pinned_mistral import PinnedMistralModel
            started = time.perf_counter()
            model = PinnedMistralModel(MODEL, REVISION)
            load_seconds = time.perf_counter() - started
            with (RUN_DIR/'cases.jsonl').open('x') as raw, (RUN_DIR/'calls.jsonl').open('x') as log, (
                    RUN_DIR/'attempts.jsonl').open('x') as attempts:
                for index, case in enumerate(cases):
                    def generate(stage, user_prompt, max_tokens):
                        nonlocal completed_calls
                        if completed_calls >= 60 or max_tokens != TOKEN_CAPS[stage]:
                            raise ValueError('Predeclared inference budget exceeded')
                        chat = model.tokenizer.apply_chat_template(
                            [{'role': 'user', 'content': user_prompt}],
                            tokenize=False, add_generation_prompt=True)
                        base = {'case_id': case['case_id'], 'stage': stage, 'prompt': user_prompt,
                                'chat_prompt': chat, 'max_tokens': max_tokens}
                        append_record(attempts, {**base, 'status': 'started',
                                                'at_utc': datetime.now(timezone.utc).isoformat()})
                        started = time.perf_counter()
                        chunks, last = [], None
                        try:
                            for chunk in stream_generate(model.model, model.tokenizer, prompt=chat,
                                                         max_tokens=max_tokens,
                                                         sampler=make_sampler(temp=0.0)):
                                chunks.append(chunk.text)
                                last = chunk
                            if last is None:
                                raise RuntimeError('No model output event')
                        except BaseException as exc:
                            append_record(attempts, {**base, 'status': 'failed',
                                                    'partial_output': ''.join(chunks),
                                                    'error_type': type(exc).__name__,
                                                    'error': str(exc)})
                            raise
                        call = {**base, 'output': ''.join(chunks),
                                'latency_seconds': time.perf_counter()-started,
                                'input_tokens': last.prompt_tokens,
                                'output_tokens': last.generation_tokens,
                                'peak_memory_GB': last.peak_memory,
                                'finish_reason': last.finish_reason,
                                'model_load_seconds': load_seconds}
                        if call['output_tokens'] > max_tokens or call['input_tokens'] < 0:
                            raise ValueError('Model token accounting violates declared cap')
                        append_record(log, call)
                        completed_calls += 1
                        return call
                    row = run_case(case, generate)
                    append_record(raw, row)
                    rows.append(row)
                    print(f'EXP-048: {index+1}/30 cases, {completed_calls}/60 calls', flush=True)
            result = summarize(cases, rows)
            result['input_sha256'] = {str(p): digest(p) for p in
                (RUN_DIR/'manifest.json', RUN_DIR/'cases.jsonl', RUN_DIR/'calls.jsonl')}
            save_new(SUMMARY, result)
            save_new(RUN_DIR/'complete.json', {'sha256': {str(p): digest(p) for p in
                (SUMMARY, RUN_DIR/'manifest.json', RUN_DIR/'cases.jsonl',
                 RUN_DIR/'calls.jsonl', RUN_DIR/'attempts.jsonl')}})
        except BaseException as exc:
            save_new(RUN_DIR/'failure.json', {'status': 'incomplete',
                'completed_cases': len(rows), 'completed_calls': completed_calls,
                'error_type': type(exc).__name__, 'error': str(exc),
                'automatic_resume': False})
            raise


def check(cases, report):
    freeze = verify_freeze(report)
    manifest = json.loads((RUN_DIR/'manifest.json').read_text())
    if (manifest['preparation_sha256'], manifest['freeze_commit']) != (
            digest(PREPARATION), freeze):
        raise ValueError('Run manifest differs from sealed preparation')
    complete = json.loads((RUN_DIR/'complete.json').read_text())
    for path, expected in complete['sha256'].items():
        if digest(path) != expected:
            raise ValueError('Completed artifact hash mismatch')
    rows = [json.loads(line) for line in (RUN_DIR/'cases.jsonl').read_text().splitlines()]
    calls = [json.loads(line) for line in (RUN_DIR/'calls.jsonl').read_text().splitlines()]
    if calls != [r['calls'][s] for r in rows for s in ('S1', 'V3')]:
        raise ValueError('Call and case logs differ')
    expected = summarize(cases, rows)
    expected['input_sha256'] = {str(p): digest(p) for p in
        (RUN_DIR/'manifest.json', RUN_DIR/'cases.jsonl', RUN_DIR/'calls.jsonl')}
    if canonical(expected) != canonical(json.loads(SUMMARY.read_text())):
        raise ValueError('Processed summary differs from raw replay')
    print('EXP-048 replay verified without model inference.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--seal', action='store_true')
    options.add_argument('--execute', action='store_true')
    options.add_argument('--check', action='store_true')
    parser.add_argument('--approval-note')
    args = parser.parse_args()
    if args.approval_note and not args.execute:
        parser.error('--approval-note is valid only with --execute')
    cases, report = preflight()
    if args.seal:
        save_new(PREPARATION, report)
        print('EXP-048 preparation sealed; model calls: 0')
    elif args.execute:
        execute(cases, report, args.approval_note)
    elif args.check:
        check(cases, report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
