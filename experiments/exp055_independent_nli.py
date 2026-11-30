"""Prepare, run or replay EXP-055 independent NLI on saved train citations."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import platform
import subprocess
import time

from experiments.exp046_evaluation import append_record, canonical, digest, save_new
from experiments.exp055_prepare_nli import (
    ARMS, CASES, DATA, MODEL, REVISION, ROWS, build_pairs,
)

ROOT = Path(__file__).resolve().parents[1]
TAG = 'exp055-independent-nli-freeze-2026-11-30'
PROTOCOL = Path('docs/exp055_independent_nli_protocol.md')
MODEL_AUDIT = Path('docs/exp055_nli_model_audit.md')
PREPARATION = Path('results/preparation/exp055_preflight.json')
RUN_DIR = Path('results/raw/exp055')
SUMMARY = Path('results/processed/exp055_summary.json')
MAX_PAIRS = 34
MAX_LENGTH = 512
THREADS = 4
LABEL_MAP = {'entailment': 'SUPPORT', 'neutral': 'INSUFFICIENT',
             'contradiction': 'CONTRADICT'}
SOURCES = [
    DATA, CASES, ROWS, PROTOCOL, MODEL_AUDIT,
    Path('results/processed/exp053_summary.json'),
    Path('experiments/exp055_prepare_nli.py'),
    Path('experiments/exp055_independent_nli.py'),
    Path('experiments/exp046_evaluation.py'),
    Path('src/verification/compact_evidence_choice.py'),
    Path('tests/test_exp055_preparation.py'),
    Path('requirements-nli-macos.lock'),
]
MODEL_FILES = ('config.json', 'model.safetensors', 'spm.model',
               'tokenizer.json', 'tokenizer_config.json',
               'special_tokens_map.json', 'added_tokens.json')


def snapshot_path():
    return (Path.home()/'.cache/huggingface/hub'/
            ('models--'+MODEL.replace('/','--'))/'snapshots'/REVISION)


def preflight():
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run EXP-055 from repository root')
    if MAX_PAIRS != 34 or MAX_LENGTH != 512 or THREADS != 4:
        raise ValueError('Frozen NLI budget or input cap changed')
    cases = json.loads(CASES.read_text())['cases']
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    prepared = json.loads(DATA.read_text())
    if prepared != build_pairs(cases, rows):
        raise ValueError('NLI fixture differs from saved EXP-053 calls')
    if len(prepared['pairs']) != MAX_PAIRS or len(prepared['links']) != 60:
        raise ValueError('Unexpected NLI pair budget or arm mapping')
    if any('gold_label' in pair or 'gold_rationales' in pair
           for pair in prepared['pairs']):
        raise ValueError('Gold annotations leaked into NLI input')
    snap = snapshot_path()
    missing = [name for name in MODEL_FILES if not (snap/name).is_file()]
    if missing:
        raise FileNotFoundError(f'Pinned NLI snapshot is incomplete: {missing}')
    config = json.loads((snap/'config.json').read_text())
    if (config.get('architectures') != ['DebertaV2ForSequenceClassification']
            or config.get('id2label') != {'0': 'entailment', '1': 'neutral',
                                         '2': 'contradiction'}):
        raise ValueError('Pinned NLI label map or architecture changed')
    import torch
    import transformers
    return prepared, {
        'experiment_id': 'EXP-055', 'status': 'prepared_not_executed',
        'source_split': 'SciFact train only',
        'n_cases': len(cases), 'unique_nli_pairs': len(prepared['pairs']),
        'maximum_forward_passes': MAX_PAIRS,
        'generator_calls': 0, 'max_input_tokens': MAX_LENGTH,
        'torch_threads': THREADS, 'device': 'cpu',
        'model': MODEL, 'revision': REVISION,
        'label_map': LABEL_MAP,
        'torch_version': torch.__version__,
        'transformers_version': transformers.__version__,
        'python_version': platform.python_version(),
        'model_file_sha256': {name: digest(snap/name) for name in MODEL_FILES},
        'source_sha256': {str(path): digest(path) for path in SOURCES},
        'freeze_tag': TAG, 'approval': 'REQUIRED_BEFORE_INFERENCE',
    }


def policy_for_arm(case, row, arm, nli_by_id, link_by_key):
    baseline = row['evaluation'][arm]['label']
    link = link_by_key[(case['case_id'], arm)]
    if baseline is None:
        return {'baseline_label': None, 'nli_label': None,
                'gate_label': None, 'reason': 'invalid_saved_output'}
    if baseline == 'INSUFFICIENT':
        if link['pair_id'] is not None:
            raise ValueError('INSUFFICIENT unexpectedly cites an NLI pair')
        return {'baseline_label': baseline, 'nli_label': None,
                'gate_label': baseline, 'reason': 'no_cited_sentence'}
    pair_id = link['pair_id']
    if pair_id is None or pair_id not in nli_by_id:
        raise ValueError('Cited Mistral label lacks an NLI verdict')
    nli_label = nli_by_id[pair_id]['mapped_label']
    gate_label = baseline if nli_label == baseline else 'INSUFFICIENT'
    return {'baseline_label': baseline, 'nli_label': nli_label,
            'gate_label': gate_label,
            'reason': 'agreed' if gate_label == baseline else 'nli_disagreement'}


def summarize(prepared, nli_calls):
    pair_ids = [pair['pair_id'] for pair in prepared['pairs']]
    if [call['pair_id'] for call in nli_calls] != pair_ids:
        raise ValueError('Incomplete or reordered NLI call log')
    nli_by_id = {call['pair_id']: call for call in nli_calls}
    if len(nli_by_id) != len(pair_ids):
        raise ValueError('Duplicate NLI pair result')
    for pair, call in zip(prepared['pairs'], nli_calls):
        if (call['premise'], call['hypothesis']) != (
                pair['premise'], pair['hypothesis']):
            raise ValueError('NLI input differs from frozen pair')
        if call['mapped_label'] != LABEL_MAP[call['nli_label']]:
            raise ValueError('NLI label mapping changed')
        if (len(call['logits']) != 3 or len(call['probabilities']) != 3
                or abs(sum(call['probabilities'])-1.0) > 1e-5
                or call['nli_label'] != (
                    'entailment', 'neutral', 'contradiction')[
                        max(range(3), key=lambda index: call['logits'][index])]
                or call['input_tokens'] != len(call['input_token_ids'])
                or call['input_tokens'] > MAX_LENGTH):
            raise ValueError('Saved NLI logits, probabilities or token count invalid')
    cases = {case['case_id']: case
             for case in json.loads(CASES.read_text())['cases']}
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    link_by_key = {(link['case_id'], link['arm']): link
                   for link in prepared['links']}
    by_arm = {}
    for arm in ARMS:
        transitions = Counter()
        correct_retained = correct_blocked = wrong_blocked = wrong_released = 0
        baseline_correct = gate_correct = abstentions = nli_scored = nli_correct = 0
        by_gold = {label: {'n': 0, 'baseline_correct': 0, 'gate_correct': 0}
                   for label in ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')}
        for row in rows:
            case = cases[row['case_id']]
            gold = case['gold_label']
            policy = policy_for_arm(case, row, arm, nli_by_id, link_by_key)
            base, gate, nli = (policy['baseline_label'], policy['gate_label'],
                               policy['nli_label'])
            transitions[(base, gate)] += 1
            baseline_correct += base == gold
            gate_correct += gate == gold
            abstentions += gate == 'INSUFFICIENT'
            by_gold[gold]['n'] += 1
            by_gold[gold]['baseline_correct'] += base == gold
            by_gold[gold]['gate_correct'] += gate == gold
            if nli is not None:
                nli_scored += 1
                nli_correct += nli == gold
            if base in ('SUPPORT', 'CONTRADICT'):
                if base == gold:
                    correct_retained += gate == base
                    correct_blocked += gate != base
                else:
                    wrong_blocked += gate == 'INSUFFICIENT'
                    wrong_released += gate == base
        by_arm[arm] = {
            'n': len(rows), 'baseline_correct': baseline_correct,
            'gate_correct': gate_correct,
            'nli_selected_sentence_correct': nli_correct,
            'nli_selected_sentence_scored': nli_scored,
            'correct_positive_retained': correct_retained,
            'correct_positive_blocked': correct_blocked,
            'wrong_positive_blocked': wrong_blocked,
            'wrong_positive_released': wrong_released,
            'gate_abstentions': abstentions,
            'by_gold_label': by_gold,
            'transitions': [
                {'baseline': base, 'gate': gate, 'n': count}
                for (base, gate), count in sorted(
                    transitions.items(), key=lambda item: str(item[0]))],
        }
    return {'experiment_id': 'EXP-055',
            'kind': 'train_only_independent_nli_development',
            'unique_nli_pairs': len(nli_calls),
            'generator_calls': 0,
            'arms': by_arm,
            'nli_label_counts': dict(Counter(call['nli_label'] for call in nli_calls)),
            'total_pair_seconds': sum(call['latency_seconds'] for call in nli_calls),
            'limitations': 'One selected sentence from saved SciFact train citations; no source-truth or end-to-end hallucination-rate result.'}


def verify_freeze(report):
    if canonical(json.loads(PREPARATION.read_text())) != canonical(report):
        raise ValueError('Sealed preflight differs from current sources or environment')
    paths = list(report['source_sha256'])
    subprocess.run(['git', 'ls-files', '--error-unmatch', '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(['git', 'rev-list', '-n', '1', TAG], text=True).strip()


def execute(prepared, report, approval_note):
    if not approval_note or len(approval_note.strip()) < 10:
        raise ValueError('Explicit author approval for EXP-055 inference required')
    if os.environ.get('HF_HUB_OFFLINE') != '1':
        raise ValueError('HF_HUB_OFFLINE=1 required')
    freeze = verify_freeze(report)
    if RUN_DIR.exists() or SUMMARY.exists():
        raise FileExistsError('EXP-055 artifact exists; no overwrite or retry')
    lock_path = Path('results/arena_runs/.inference.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        RUN_DIR.mkdir(parents=True, exist_ok=False)
        calls = []
        try:
            save_new(RUN_DIR/'manifest.json', {
                'experiment_id': 'EXP-055',
                'started_at_utc': datetime.now(timezone.utc).isoformat(),
                'approval_note': approval_note, 'freeze_commit': freeze,
                'preparation_sha256': digest(PREPARATION), 'config': report})
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            torch.set_num_threads(THREADS)
            snapshot = str(snapshot_path())
            tokenizer = AutoTokenizer.from_pretrained(
                snapshot, local_files_only=True, trust_remote_code=False)
            model = AutoModelForSequenceClassification.from_pretrained(
                snapshot, local_files_only=True, trust_remote_code=False,
                use_safetensors=True).cpu().eval()
            if model.config.id2label != {0: 'entailment', 1: 'neutral',
                                          2: 'contradiction'}:
                raise ValueError('Loaded NLI labels differ from pinned config')
            with (RUN_DIR/'calls.jsonl').open('x') as raw, (
                    RUN_DIR/'attempts.jsonl').open('x') as attempts:
                for pair in prepared['pairs']:
                    if len(calls) >= MAX_PAIRS:
                        raise ValueError('NLI forward-pass budget exceeded')
                    base = {'pair_id': pair['pair_id'],
                            'premise': pair['premise'],
                            'hypothesis': pair['hypothesis']}
                    append_record(attempts, {**base, 'status': 'started',
                        'at_utc': datetime.now(timezone.utc).isoformat()})
                    started = time.perf_counter()
                    try:
                        full = tokenizer(pair['premise'], pair['hypothesis'],
                                         truncation=False)
                        encoded = tokenizer(pair['premise'], pair['hypothesis'],
                            truncation=True, max_length=MAX_LENGTH,
                            return_tensors='pt')
                        with torch.inference_mode():
                            logits = model(**encoded).logits[0].cpu()
                            probs = torch.softmax(logits, dim=-1)
                        label = model.config.id2label[int(torch.argmax(logits))]
                    except BaseException as exc:
                        append_record(attempts, {**base, 'status': 'failed',
                            'error_type': type(exc).__name__, 'error': str(exc)})
                        raise
                    call = {**base,
                            'input_token_ids': encoded['input_ids'][0].tolist(),
                            'input_tokens': len(encoded['input_ids'][0]),
                            'untruncated_input_tokens': len(full['input_ids']),
                            'truncated': len(full['input_ids']) > MAX_LENGTH,
                            'logits': [float(x) for x in logits.tolist()],
                            'probabilities': [float(x) for x in probs.tolist()],
                            'nli_label': label, 'mapped_label': LABEL_MAP[label],
                            'latency_seconds': time.perf_counter()-started}
                    append_record(raw, call)
                    calls.append(call)
                    print(f'EXP-055: {len(calls)}/{MAX_PAIRS} NLI pairs', flush=True)
            result = summarize(prepared, calls)
            result['input_sha256'] = {str(p): digest(p) for p in
                (RUN_DIR/'manifest.json', RUN_DIR/'calls.jsonl')}
            save_new(SUMMARY, result)
            save_new(RUN_DIR/'complete.json', {'sha256': {str(p): digest(p) for p in
                (SUMMARY, RUN_DIR/'manifest.json', RUN_DIR/'calls.jsonl',
                 RUN_DIR/'attempts.jsonl')}})
        except BaseException as exc:
            save_new(RUN_DIR/'failure.json', {'status': 'incomplete',
                'completed_nli_pairs': len(calls), 'error_type': type(exc).__name__,
                'error': str(exc), 'automatic_resume': False})
            raise


def check(prepared, report):
    freeze = verify_freeze(report)
    manifest = json.loads((RUN_DIR/'manifest.json').read_text())
    if (manifest['preparation_sha256'], manifest['freeze_commit']) != (
            digest(PREPARATION), freeze):
        raise ValueError('Run manifest differs from sealed preparation')
    complete = json.loads((RUN_DIR/'complete.json').read_text())
    for path, expected in complete['sha256'].items():
        if digest(path) != expected:
            raise ValueError('Completed artifact hash mismatch')
    calls = [json.loads(line) for line in (RUN_DIR/'calls.jsonl').read_text().splitlines()]
    result = summarize(prepared, calls)
    result['input_sha256'] = {str(p): digest(p) for p in
        (RUN_DIR/'manifest.json', RUN_DIR/'calls.jsonl')}
    if canonical(result) != canonical(json.loads(SUMMARY.read_text())):
        raise ValueError('Processed summary differs from raw replay')
    print('EXP-055 sealed-source raw replay verified; model calls: 0')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--seal', action='store_true')
    modes.add_argument('--execute', action='store_true')
    modes.add_argument('--check', action='store_true')
    parser.add_argument('--approval-note')
    args = parser.parse_args()
    if args.approval_note and not args.execute:
        parser.error('--approval-note only valid with --execute')
    prepared, report = preflight()
    if args.seal:
        save_new(PREPARATION, report)
        print('EXP-055 preflight sealed; NLI forward passes: 0')
    elif args.execute:
        execute(prepared, report, args.approval_note)
    elif args.check:
        check(prepared, report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
