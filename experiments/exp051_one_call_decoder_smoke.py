"""Prepare or run one real-model MLX integration call; default: no inference."""
import argparse
from datetime import datetime, timezone
import fcntl
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import time

from experiments.check_finite_json_mlx_integration import smoke as dummy_smoke
from experiments.exp040_generated_answers import MODEL, REVISION
from experiments.exp046_evaluation import append_record, model_cache, save_new
from experiments.exp049_prepare_scifact import MANIFEST, build_manifest
from experiments.exp051_prepare_smoke import DATA, PRIOR, audit, build_case
from experiments.scifact_dataset import ARCHIVE, LICENSE, members, records
from src.verification.compact_evidence_choice import (
    interpret_choice, prepare_closed_choice,
)
from src.verification.finite_json_choice import (
    completed_choice, make_mlx_logits_processor,
)

ROOT = Path(__file__).resolve().parents[1]
TAG = 'exp051-one-call-smoke-freeze-2026-11-29'
PROTOCOL = Path('docs/exp051_one_call_decoder_smoke_protocol.md')
PREPARATION = Path('results/preparation/exp051_preflight.json')
RUN_DIR = Path('results/raw/exp051')
SUMMARY = Path('results/processed/exp051_technical_summary.json')
MAX_TOKENS = 64
SOURCES = [
    DATA, *PRIOR, MANIFEST, ARCHIVE, LICENSE, PROTOCOL,
    Path('experiments/check_finite_json_mlx_integration.py'),
    Path('experiments/exp051_prepare_smoke.py'),
    Path('experiments/exp051_one_call_decoder_smoke.py'),
    Path('experiments/exp049_prepare_scifact.py'),
    Path('experiments/scifact_dataset.py'),
    Path('experiments/exp040_generated_answers.py'),
    Path('experiments/exp046_evaluation.py'),
    Path('src/verification/compact_evidence_choice.py'),
    Path('src/verification/finite_json_choice.py'),
    Path('src/verification/source_provenance_candidate.py'),
    Path('src/models/pinned_mistral.py'), Path('src/models/mistral.py'),
    Path('tests/test_exp051_smoke.py'),
    Path('tests/test_finite_json_choice.py'),
    Path('requirements-mlx-macos.lock'),
]


def digest(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def preflight():
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run EXP-051 from repository root')
    if (MODEL, REVISION, MAX_TOKENS) != (
            'mlx-community/Mistral-7B-Instruct-v0.3-4bit',
            'a4b8f870474b0eb527f466a03fbc187830d271f5', 64):
        raise ValueError('Model or cap differs from declared protocol')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    train = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
             for item in records(files['data/claims_train.jsonl'])]
    dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
           for item in records(files['data/claims_dev.jsonl'])]
    prior_cases = [case for path in PRIOR
                   for case in json.loads(path.read_text())['cases']]
    case = json.loads(DATA.read_text())
    if case != build_case(train, dev, corpus, prior_cases):
        raise ValueError('Technical case differs from deterministic builder')
    raw_manifest = build_manifest(corpus)
    if MANIFEST.read_bytes() != raw_manifest:
        raise ValueError('Pinned abstract registry changed')
    fixture = audit(case, dev, prior_cases, raw_manifest)
    dummy = dummy_smoke()
    from transformers import AutoTokenizer
    cache = (Path.home()/'.cache/huggingface/hub'/
             ('models--'+MODEL.replace('/','--'))/'snapshots'/REVISION)
    tokenizer = AutoTokenizer.from_pretrained(str(cache), local_files_only=True)
    prepared = prepare_closed_choice(case['claim'], case['documents'],
        lambda text: tokenizer.encode(text, add_special_tokens=False))
    if (prepared['max_choice_tokens_including_eos'] > MAX_TOKENS
            or tokenizer.eos_token_id is None
            or any(tokenizer.decode(seq, skip_special_tokens=True) != text
                   for text, seq in zip(prepared['choices'], prepared['sequences']))):
        raise ValueError('Closed JSON choices do not fit or round-trip')
    return case, {
        'experiment_id': 'EXP-051', 'status': 'prepared_not_executed',
        'purpose': 'technical_integration_smoke_only',
        'model': MODEL, 'revision': REVISION, 'temperature': 0,
        'planned_calls': 1, 'max_tokens': MAX_TOKENS,
        'fixture_audit': fixture, 'dummy_streaming_smoke': dummy,
        'number_of_json_choices': len(prepared['choices']),
        'max_choice_tokens_including_eos': prepared['max_choice_tokens_including_eos'],
        'tokenizer_eos_id': tokenizer.eos_token_id,
        'python': platform.python_version(),
        'runtime_versions': {name: version(name)
                             for name in ('mlx', 'mlx-lm', 'transformers')},
        'model_cache': model_cache(),
        'source_sha256': {str(path): digest(path) for path in SOURCES},
        'freeze_tag': TAG, 'approval': 'REQUIRED_BEFORE_INFERENCE',
    }


def technical_result(case, call):
    choices = [list(s) for s in call['allowed_token_sequences']]
    token_valid = completed_choice(call['generated_token_ids'],
                                   tuple(tuple(s) for s in choices))
    text_valid = call['output'] in call['allowed_json_texts']
    aligned = (text_valid and call['generated_token_ids'] ==
               choices[call['allowed_json_texts'].index(call['output'])])
    if (call['finish_reason'] != 'stop' or not token_valid or not aligned
            or call['output_tokens'] > MAX_TOKENS):
        raise ValueError('Constrained generation did not finish one exact JSON choice')
    interpreted = interpret_choice(call['output'], case['claim'], case['documents'])
    if not interpreted['citation_valid']:
        raise ValueError('Selected citation does not refer to a supplied sentence')
    return {'experiment_id': 'EXP-051', 'technical_status': 'PASS',
            'case_id': case['claim_id'], 'model_calls': 1,
            'finish_reason': call['finish_reason'],
            'token_choice_complete': token_valid, 'exact_json_choice': text_valid,
            'token_text_alignment': aligned,
            'citation_valid': interpreted['citation_valid'],
            'selected_label': interpreted['label'],
            'input_tokens': call['input_tokens'],
            'output_tokens': call['output_tokens'],
            'call_seconds': call['latency_seconds'],
            'peak_MLX_process_memory_GB': call['peak_memory_GB'],
            'semantic_support_verified': False,
            'factual_truth_established': False,
            'limitation': 'One-call technical integration smoke; no model-quality or hallucination efficacy result.'}


def verify_freeze(report):
    if canonical(json.loads(PREPARATION.read_text())) != canonical(report):
        raise ValueError('Sealed preflight differs from current sources or environment')
    paths = list(report['source_sha256'])
    subprocess.run(['git', 'ls-files', '--error-unmatch', '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(['git', 'rev-list', '-n', '1', TAG], text=True).strip()


def execute(case, report, approval_note):
    if not approval_note or len(approval_note.strip()) < 10:
        raise ValueError('Explicit author approval for the one-call smoke required')
    if os.environ.get('HF_HUB_OFFLINE') != '1':
        raise ValueError('HF_HUB_OFFLINE=1 required')
    freeze = verify_freeze(report)
    if RUN_DIR.exists() or SUMMARY.exists():
        raise FileExistsError('EXP-051 artifact exists; no overwrite or retry')
    lock_path = Path('results/arena_runs/.inference.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        RUN_DIR.mkdir(parents=True, exist_ok=False)
        completed = 0
        try:
            save_new(RUN_DIR/'manifest.json', {
                'experiment_id': 'EXP-051', 'started_at_utc': datetime.now(timezone.utc).isoformat(),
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
            prepared = prepare_closed_choice(case['claim'], case['documents'],
                lambda text: model.tokenizer.encode(text, add_special_tokens=False))
            chat = model.tokenizer.apply_chat_template(
                [{'role': 'user', 'content': prepared['prompt']}],
                tokenize=False, add_generation_prompt=True)
            add_special = (model.tokenizer.bos_token is None or
                           not chat.startswith(model.tokenizer.bos_token))
            prompt_ids = model.tokenizer.encode(chat, add_special_tokens=add_special)
            sequences = prepared['sequences']
            processor = make_mlx_logits_processor(len(prompt_ids), sequences,
                                                   report['tokenizer_eos_id'])
            base = {'case_id': case['claim_id'], 'arm': 'constrained_compact',
                    'prompt': prepared['prompt'], 'chat_prompt': chat,
                    'prompt_token_count': len(prompt_ids),
                    'max_tokens': MAX_TOKENS,
                    'allowed_json_texts': list(prepared['choices']),
                    'allowed_token_sequences': [list(s) for s in sequences]}
            with (RUN_DIR/'attempts.jsonl').open('x') as attempts:
                append_record(attempts, {**base, 'status': 'started',
                                        'at_utc': datetime.now(timezone.utc).isoformat()})
                started = time.perf_counter()
                chunks, token_ids, last = [], [], None
                try:
                    for chunk in stream_generate(model.model, model.tokenizer,
                                                 prompt=prompt_ids, max_tokens=MAX_TOKENS,
                                                 sampler=make_sampler(temp=0.0),
                                                 logits_processors=[processor]):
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
            save_new(RUN_DIR/'call.json', call)
            completed = 1
            result = technical_result(case, call)
            result['input_sha256'] = {str(path): digest(path) for path in
                (RUN_DIR/'manifest.json', RUN_DIR/'call.json', RUN_DIR/'attempts.jsonl')}
            save_new(SUMMARY, result)
            save_new(RUN_DIR/'complete.json', {'sha256': {str(path): digest(path) for path in
                (SUMMARY, RUN_DIR/'manifest.json', RUN_DIR/'call.json',
                 RUN_DIR/'attempts.jsonl')}})
            print('EXP-051 one-call integration smoke passed')
        except BaseException as exc:
            save_new(RUN_DIR/'failure.json', {'status': 'incomplete',
                'completed_calls': completed, 'error_type': type(exc).__name__,
                'error': str(exc), 'automatic_retry': False})
            raise


def check(case, report):
    freeze = verify_freeze(report)
    manifest = json.loads((RUN_DIR/'manifest.json').read_text())
    if (manifest['preparation_sha256'], manifest['freeze_commit']) != (
            digest(PREPARATION), freeze):
        raise ValueError('Run manifest differs from frozen preparation')
    complete = json.loads((RUN_DIR/'complete.json').read_text())
    for path, expected in complete['sha256'].items():
        if digest(path) != expected:
            raise ValueError('Completed artifact hash mismatch')
    call = json.loads((RUN_DIR/'call.json').read_text())
    expected = technical_result(case, call)
    expected['input_sha256'] = {str(path): digest(path) for path in
        (RUN_DIR/'manifest.json', RUN_DIR/'call.json', RUN_DIR/'attempts.jsonl')}
    if canonical(expected) != canonical(json.loads(SUMMARY.read_text())):
        raise ValueError('Technical summary differs from saved call')
    print('EXP-051 raw-to-summary technical replay verified; model calls: 0')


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
    case, report = preflight()
    if args.seal:
        save_new(PREPARATION, report)
        print('EXP-051 preflight sealed; model calls: 0')
    elif args.execute:
        execute(case, report, args.approval_note)
    elif args.check:
        check(case, report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
