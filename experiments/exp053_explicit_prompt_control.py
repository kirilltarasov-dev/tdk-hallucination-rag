"""Prepare, execute or replay EXP-053; default mode makes no model calls."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import fcntl
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import time

from experiments import exp049_scifact_compact_output as scoring
from experiments.check_finite_json_mlx_integration import smoke as dummy_smoke
from experiments.exp040_generated_answers import MODEL, REVISION
from experiments.exp046_evaluation import append_record, model_cache, save_new
from experiments.exp049_prepare_scifact import MANIFEST, build_manifest
from experiments.exp053_prepare_scifact import DATA, PRIOR, SMOKE, audit, build_cases
from experiments.scifact_dataset import ARCHIVE, LICENSE, members, records
from src.verification.compact_evidence_choice import build_prompt, prepare_closed_choice
from src.verification.finite_json_choice import make_mlx_logits_processor

ROOT = Path(__file__).resolve().parents[1]
TAG = 'exp053-explicit-prompt-freeze-2026-11-30'
PROTOCOL = Path('docs/exp053_explicit_prompt_control_protocol.md')
PREPARATION = Path('results/preparation/exp053_preflight.json')
RUN_DIR = Path('results/raw/exp053')
SUMMARY = Path('results/processed/exp053_summary.json')
TECHNICAL_GATE = Path('results/processed/exp051_technical_summary.json')
ARMS = scoring.ARMS
MAX_TOKENS = scoring.MAX_TOKENS
SOURCES = [
    DATA, *PRIOR, SMOKE, MANIFEST, ARCHIVE, LICENSE, PROTOCOL, TECHNICAL_GATE,
    Path('results/processed/exp052_summary.json'),
    Path('results/processed/exp052_posthoc_diagnostic.json'),
    Path('experiments/exp053_prepare_scifact.py'),
    Path('experiments/exp053_explicit_prompt_control.py'),
    Path('experiments/exp052_prepare_scifact.py'),
    Path('experiments/exp052_scifact_compact_comparison.py'),
    Path('experiments/check_finite_json_mlx_integration.py'),
    Path('experiments/exp049_prepare_scifact.py'),
    Path('experiments/exp049_scifact_compact_output.py'),
    Path('experiments/scifact_dataset.py'),
    Path('experiments/exp040_generated_answers.py'),
    Path('experiments/exp046_evaluation.py'),
    Path('src/verification/compact_evidence_choice.py'),
    Path('src/verification/finite_json_choice.py'),
    Path('src/verification/source_provenance_candidate.py'),
    Path('src/models/pinned_mistral.py'), Path('src/models/mistral.py'),
    Path('tests/test_exp053_preparation.py'),
    Path('tests/test_finite_json_choice.py'),
    Path('requirements-mlx-macos.lock'),
]


def digest(path):
    return scoring.digest(path)


def canonical(value):
    return scoring.canonical(value)


def explicit_prompt(claim, documents):
    base = build_prompt(claim, documents)
    anchor = 'Return exactly one JSON object with label, source_id, and sentence_index.'
    if base.count(anchor) != 1:
        raise ValueError('Base prompt contract changed')
    rules = (
        'Use exactly one label: SUPPORT, CONTRADICT, or INSUFFICIENT.\n'
        'For INSUFFICIENT, set source_id and sentence_index to null.\n'
        'For SUPPORT or CONTRADICT, cite one listed source_id and its zero-based sentence_index.\n'
        + anchor
    )
    return base.replace(anchor, rules)


def preflight():
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run EXP-053 from repository root')
    if (MODEL, REVISION, MAX_TOKENS) != (
            'mlx-community/Mistral-7B-Instruct-v0.3-4bit',
            'a4b8f870474b0eb527f466a03fbc187830d271f5', 64):
        raise ValueError('Model or generation cap changed')
    gate = json.loads(TECHNICAL_GATE.read_text())
    if (gate['experiment_id'], gate['technical_status'], gate['model_calls'],
            gate['token_choice_complete'], gate['exact_json_choice'],
            gate['token_text_alignment']) != ('EXP-051', 'PASS', 1, True, True, True):
        raise ValueError('One-call real-model technical gate not satisfied')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    train = records(files['data/claims_train.jsonl'])
    dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
           for item in records(files['data/claims_dev.jsonl'])]
    prior_cases = [case for path in PRIOR
                   for case in json.loads(path.read_text())['cases']]
    prior_smoke = json.loads(SMOKE.read_text())
    cases = json.loads(DATA.read_text())['cases']
    if cases != build_cases(train, dev, corpus, prior_cases, prior_smoke):
        raise ValueError('Fresh fixture differs from deterministic builder')
    raw_manifest = build_manifest(corpus)
    if MANIFEST.read_bytes() != raw_manifest:
        raise ValueError('Pinned source registry differs from archive')
    fixture = audit(cases, dev, corpus, prior_cases, prior_smoke, raw_manifest)
    dummy = dummy_smoke()
    from transformers import AutoTokenizer
    cache = (Path.home()/'.cache/huggingface/hub'/
             ('models--'+MODEL.replace('/','--'))/'snapshots'/REVISION)
    tokenizer = AutoTokenizer.from_pretrained(str(cache), local_files_only=True)
    encode = lambda text: tokenizer.encode(text, add_special_tokens=False)
    max_choice_tokens, max_choices = 0, 0
    for case in cases:
        prompt = explicit_prompt(case['claim'], case['documents'])
        if ('Use exactly one label: SUPPORT, CONTRADICT, or INSUFFICIENT.' not in prompt
                or 'For INSUFFICIENT, set source_id and sentence_index to null.' not in prompt):
            raise ValueError('Explicit prompt contract changed')
        prepared = prepare_closed_choice(case['claim'], case['documents'], encode)
        if any(tokenizer.decode(seq, skip_special_tokens=True) != text
               for text, seq in zip(prepared['choices'], prepared['sequences'])):
            raise ValueError('Tokenizer changes a closed JSON alternative')
        if tokenizer.eos_token_id in (t for seq in prepared['sequences'] for t in seq):
            raise ValueError('EOS occurs inside an authored JSON alternative')
        max_choice_tokens = max(max_choice_tokens,
                                prepared['max_choice_tokens_including_eos'])
        max_choices = max(max_choices, len(prepared['choices']))
    if max_choice_tokens > MAX_TOKENS or tokenizer.eos_token_id is None:
        raise ValueError('Choice exceeds token cap or tokenizer lacks EOS')
    return cases, {
        'experiment_id': 'EXP-053', 'status': 'prepared_not_executed',
        'model': MODEL, 'revision': REVISION, 'temperature': 0,
        'cases': len(cases), 'arms': list(ARMS), 'planned_calls': 60,
        'max_tokens_per_call': MAX_TOKENS,
        'maximum_generated_tokens': 3840,
        'fixture_audit': fixture, 'dummy_streaming_smoke': dummy,
        'exp051_technical_gate_sha256': digest(TECHNICAL_GATE),
        'max_choice_tokens_including_eos': max_choice_tokens,
        'max_choices_per_case': max_choices,
        'tokenizer_eos_id': tokenizer.eos_token_id,
        'python': platform.python_version(),
        'runtime_versions': {name: version(name)
                             for name in ('mlx', 'mlx-lm', 'transformers')},
        'model_cache': model_cache(),
        'source_sha256': {str(path): digest(path) for path in SOURCES},
        'freeze_tag': TAG, 'approval': 'REQUIRED_BEFORE_INFERENCE',
    }


def run_case(case, generate, reverse_order=False):
    prompt = explicit_prompt(case['claim'], case['documents'])
    order = tuple(reversed(ARMS)) if reverse_order else ARMS
    calls = {arm: generate(arm, prompt, MAX_TOKENS, case) for arm in order}
    evaluation = {arm: scoring.evaluate_output(case, calls[arm]) for arm in ARMS}
    return {'experiment_id': 'EXP-053', 'case_id': case['case_id'],
            'claim_id': case['claim_id'], 'gold_label': case['gold_label'],
            'call_order': list(order), 'calls': calls, 'evaluation': evaluation}


def summarize(cases, rows):
    if len(rows) != len(cases) or [r['case_id'] for r in rows] != [c['case_id'] for c in cases]:
        raise ValueError('Incomplete or reordered case log')
    for index, (case, row) in enumerate(zip(cases, rows)):
        def saved(arm, prompt, max_tokens, _case):
            call = row['calls'][arm]
            if (call['case_id'], call['arm'], call['prompt'], call['max_tokens']) != (
                    case['case_id'], arm, prompt, max_tokens):
                raise ValueError('Saved call differs from frozen model input')
            return call
        if canonical(run_case(case, saved, bool(index % 2))) != canonical(row):
            raise ValueError('Per-case replay differs from saved evaluation')
    by_arm = {}
    for arm in ARMS:
        values = [row['evaluation'][arm] for row in rows]
        calls = [row['calls'][arm] for row in rows]
        by_arm[arm] = {
            'n': len(values),
            'json_parseable': sum(x['json_parseable'] for x in values),
            'schema_valid': sum(x['schema_valid'] for x in values),
            'exact_choice': sum(x['exact_choice'] for x in values),
            'citation_valid': sum(x['citation_valid'] for x in values),
            'correct_labels': sum(x['label_correct'] is True for x in values),
            'invalid_outputs': sum(not x['schema_valid'] for x in values),
            'gold_single_sentence_rationale_hits': sum(x['gold_rationale_hit'] is True for x in values),
            'gold_single_sentence_rationale_eligible': sum(
                case['gold_label'] != 'INSUFFICIENT' for case in cases),
            'unknown_predictions': sum(x['label'] == 'INSUFFICIENT' for x in values),
            'constrained_sequence_complete': sum(x['constrained_sequence_complete'] for x in values),
            'by_gold_label': {label: {
                'n': sum(c['gold_label'] == label for c in cases),
                'correct_labels': sum(c['gold_label'] == label and
                                      row['evaluation'][arm]['label_correct'] is True
                                      for c, row in zip(cases, rows))}
                for label in ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')},
            'input_tokens': sum(c['input_tokens'] for c in calls),
            'output_tokens': sum(c['output_tokens'] for c in calls),
            'call_seconds': sum(c['latency_seconds'] for c in calls),
            'peak_MLX_process_memory_GB': max(c['peak_memory_GB'] for c in calls),
        }
    correctness = Counter((row['evaluation'][ARMS[0]]['label_correct'],
                           row['evaluation'][ARMS[1]]['label_correct']) for row in rows)
    transitions = Counter(
        (row['evaluation']['free_compact']['label'],
         row['evaluation']['constrained_compact']['label']) for row in rows)
    return {'experiment_id': 'EXP-053', 'kind': 'train_only_prompt_control',
            'n': len(rows), 'arms': by_arm,
            'paired_label_correct': [
                {'free': pair[0], 'constrained': pair[1], 'n': n}
                for pair, n in sorted(correctness.items(), key=lambda item: str(item[0]))],
            'paired_prediction_transitions': [
                {'free': free, 'constrained': constrained, 'n': n}
                for (free, constrained), n in sorted(
                    transitions.items(), key=lambda item: str(item[0]))],
            'model_calls': 2*len(rows),
            'limitations': 'Train-only cited abstracts; no real retriever, independently validated source truth, or end-to-end hallucination rate.'}


def verify_freeze(report):
    if canonical(json.loads(PREPARATION.read_text())) != canonical(report):
        raise ValueError('Sealed preflight differs from current sources or environment')
    paths = list(report['source_sha256'])
    subprocess.run(['git', 'ls-files', '--error-unmatch', '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(['git', 'rev-list', '-n', '1', TAG], text=True).strip()


def execute(cases, report, approval_note):
    if not approval_note or len(approval_note.strip()) < 10:
        raise ValueError('Explicit author approval for EXP-053 inference required')
    if os.environ.get('HF_HUB_OFFLINE') != '1':
        raise ValueError('HF_HUB_OFFLINE=1 required')
    freeze = verify_freeze(report)
    if RUN_DIR.exists() or SUMMARY.exists():
        raise FileExistsError('EXP-053 artifact exists; no overwrite or automatic retry')
    lock_path = Path('results/arena_runs/.inference.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        RUN_DIR.mkdir(parents=True, exist_ok=False)
        rows, completed_calls = [], 0
        try:
            save_new(RUN_DIR/'manifest.json', {
                'experiment_id': 'EXP-053', 'started_at_utc': datetime.now(timezone.utc).isoformat(),
                'approval_note': approval_note, 'freeze_commit': freeze,
                'preparation_sha256': digest(PREPARATION),
                'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                'platform': platform.platform(), 'config': report})
            from mlx_lm import stream_generate
            from mlx_lm.sample_utils import make_sampler
            from src.models.pinned_mistral import PinnedMistralModel
            started = time.perf_counter()
            model = PinnedMistralModel(MODEL, REVISION)
            load_seconds = time.perf_counter()-started
            with (RUN_DIR/'cases.jsonl').open('x') as raw, (RUN_DIR/'calls.jsonl').open('x') as log, (
                    RUN_DIR/'attempts.jsonl').open('x') as attempts:
                for index, case in enumerate(cases):
                    def generate(arm, user_prompt, max_tokens, current_case):
                        nonlocal completed_calls
                        if completed_calls >= 60 or max_tokens != MAX_TOKENS:
                            raise ValueError('Predeclared inference budget exceeded')
                        chat = model.tokenizer.apply_chat_template(
                            [{'role': 'user', 'content': user_prompt}],
                            tokenize=False, add_generation_prompt=True)
                        add_special = (model.tokenizer.bos_token is None or
                                       not chat.startswith(model.tokenizer.bos_token))
                        prompt_ids = model.tokenizer.encode(chat, add_special_tokens=add_special)
                        prepared = prepare_closed_choice(
                            current_case['claim'], current_case['documents'],
                            lambda text: model.tokenizer.encode(text, add_special_tokens=False))
                        sequences = prepared['sequences']
                        if prepared['max_choice_tokens_including_eos'] > max_tokens:
                            raise ValueError('Choice exceeds frozen output cap')
                        processors = ([make_mlx_logits_processor(len(prompt_ids), sequences,
                                         report['tokenizer_eos_id'])]
                                      if arm == 'constrained_compact' else None)
                        base = {'case_id': current_case['case_id'], 'arm': arm,
                                'prompt': user_prompt, 'chat_prompt': chat,
                                'prompt_token_count': len(prompt_ids),
                                'max_tokens': max_tokens,
                                'allowed_token_sequences': [list(s) for s in sequences]
                                  if arm == 'constrained_compact' else None}
                        append_record(attempts, {**base, 'status': 'started',
                                                'at_utc': datetime.now(timezone.utc).isoformat()})
                        started = time.perf_counter()
                        chunks, token_ids, last = [], [], None
                        try:
                            for chunk in stream_generate(model.model, model.tokenizer,
                                                         prompt=prompt_ids, max_tokens=max_tokens,
                                                         sampler=make_sampler(temp=0.0),
                                                         logits_processors=processors):
                                chunks.append(chunk.text)
                                if chunk.finish_reason != 'stop':
                                    token_ids.append(int(chunk.token))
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
                                'generated_token_ids': token_ids,
                                'finish_reason': last.finish_reason,
                                'input_tokens': last.prompt_tokens,
                                'output_tokens': last.generation_tokens,
                                'latency_seconds': time.perf_counter()-started,
                                'peak_memory_GB': last.peak_memory,
                                'model_load_seconds': load_seconds}
                        if call['output_tokens'] > max_tokens or call['input_tokens'] != len(prompt_ids):
                            raise ValueError('Token accounting violates frozen cap')
                        append_record(log, call)
                        completed_calls += 1
                        return call
                    row = run_case(case, generate, bool(index % 2))
                    append_record(raw, row)
                    rows.append(row)
                    print(f'EXP-053: {index+1}/30 cases, {completed_calls}/60 calls', flush=True)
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
    if calls != [r['calls'][arm] for r in rows for arm in r['call_order']]:
        raise ValueError('Call log differs from case log')
    expected = summarize(cases, rows)
    expected['input_sha256'] = {str(p): digest(p) for p in
        (RUN_DIR/'manifest.json', RUN_DIR/'cases.jsonl', RUN_DIR/'calls.jsonl')}
    if canonical(expected) != canonical(json.loads(SUMMARY.read_text())):
        raise ValueError('Processed summary differs from raw replay')
    print('EXP-053 sealed-source raw replay verified; model calls: 0')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--seal', action='store_true')
    options.add_argument('--execute', action='store_true')
    options.add_argument('--check', action='store_true')
    parser.add_argument('--approval-note')
    args = parser.parse_args()
    if args.approval_note and not args.execute:
        parser.error('--approval-note only valid with --execute')
    cases, report = preflight()
    if args.seal:
        save_new(PREPARATION, report)
        print('EXP-053 preflight sealed; model calls: 0')
    elif args.execute:
        execute(cases, report, args.approval_note)
    elif args.check:
        check(cases, report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
