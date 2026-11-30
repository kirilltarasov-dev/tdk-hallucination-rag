"""EXP-056: matched sentence versus complete-abstract NLI development control."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import time

from experiments.exp046_evaluation import append_record, canonical, digest, save_new
from experiments.exp055_independent_nli import (
    LABEL_MAP, MAX_LENGTH, MODEL_FILES, THREADS, snapshot_path,
)
from experiments.exp055_prepare_nli import (
    ARMS, CASES, DATA as SENTENCE_DATA, MODEL, REVISION, ROWS,
)

ROOT = Path(__file__).resolve().parents[1]
TAG = 'exp056-full-abstract-freeze-2026-11-30'
DATA = Path('data/scifact/exp056_full_abstract_pairs.json')
PROTOCOL = Path('docs/exp056_full_abstract_nli_protocol.md')
PREPARATION = Path('results/preparation/exp056_preflight.json')
OLD_PREPARATION = Path('results/preparation/exp055_preflight.json')
OLD_CALLS = Path('results/raw/exp055/calls.jsonl')
OLD_RECEIPT = Path('results/processed/exp055_recovery_manifest.json')
RUN_DIR = Path('results/raw/exp056')
SUMMARY = Path('results/processed/exp056_summary.json')
MAX_PAIRS = 21
SOURCES = [DATA, PROTOCOL, CASES, ROWS, SENTENCE_DATA, OLD_PREPARATION,
           OLD_CALLS, OLD_RECEIPT,
           Path('experiments/exp056_full_abstract_nli.py'),
           Path('experiments/exp055_independent_nli.py'),
           Path('experiments/exp055_prepare_nli.py'),
           Path('experiments/exp046_evaluation.py'),
           Path('tests/test_exp056_full_abstract.py'),
           Path('requirements-nli-macos.lock')]


def tokenizer():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(str(snapshot_path()), local_files_only=True,
                                         trust_remote_code=False)


def build_fixture(cases, sentence_fixture, encode_pair):
    """Use only claim, cited text and token lengths; never gold annotations."""
    by_case = {case['case_id']: case for case in cases}
    abstracts, mapping = {}, {}
    for old in sentence_fixture['pairs']:
        case = by_case[old['case_id']]
        source = old['source_id']
        if old['premise'] != case['documents'][source][old['sentence_index']]:
            raise ValueError('Saved sentence differs from source abstract')
        if old['hypothesis'] != case['claim']:
            raise ValueError('Saved hypothesis differs from frozen claim')
        pair_id = f'E056-{case["case_id"]}-{source}'
        mapping[old['pair_id']] = pair_id
        if pair_id not in abstracts:
            premise = ' '.join(case['documents'][source])
            count = len(encode_pair(premise, case['claim']))
            abstracts[pair_id] = {
                'pair_id': pair_id, 'case_id': case['case_id'], 'source_id': source,
                'premise': premise, 'hypothesis': case['claim'],
                'input_tokens': count, 'eligible': count <= MAX_LENGTH,
            }
    ordered = [abstracts[key] for key in sorted(abstracts)]
    return {'experiment_id': 'EXP-056', 'status': 'prepared_not_executed',
            'source_split': 'SciFact train only', 'max_input_tokens': MAX_LENGTH,
            'pairs': [pair for pair in ordered if pair['eligible']],
            'excluded_pairs': [{**pair, 'reason': 'complete_abstract_exceeds_512_tokens'}
                               for pair in ordered if not pair['eligible']],
            'sentence_to_abstract': mapping}


def rebuilt_fixture():
    tok = tokenizer()
    return build_fixture(json.loads(CASES.read_text())['cases'],
                         json.loads(SENTENCE_DATA.read_text()),
                         lambda premise, claim: tok(premise, claim,
                                                    truncation=False)['input_ids'])


def preflight():
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run EXP-056 from repository root')
    fixture = json.loads(DATA.read_text())
    if fixture != rebuilt_fixture():
        raise ValueError('Fixture differs from complete-source/tokenizer rebuild')
    if len(fixture['pairs']) != MAX_PAIRS or len(fixture['excluded_pairs']) != 2:
        raise ValueError('Expected 21 eligible and two excluded abstract pairs')
    for path, expected in json.loads(OLD_RECEIPT.read_text())['sha256'].items():
        if digest(path) != expected:
            raise ValueError('Audited EXP-055 artifact changed')
    previous = json.loads(OLD_PREPARATION.read_text())
    model_hashes = {name: digest(snapshot_path()/name) for name in MODEL_FILES}
    if model_hashes != previous['model_file_sha256']:
        raise ValueError('NLI model or tokenizer changed since EXP-055')
    import torch
    import transformers
    if (torch.__version__, transformers.__version__) != (
            previous['torch_version'], previous['transformers_version']):
        raise ValueError('NLI runtime changed since sentence condition')
    return fixture, {
        'experiment_id': 'EXP-056', 'status': 'prepared_not_executed',
        'model': MODEL, 'revision': REVISION, 'device': 'cpu',
        'torch_threads': THREADS, 'torch_version': torch.__version__,
        'transformers_version': transformers.__version__,
        'model_forward_dtype': 'torch.float16',
        'probability_logging_dtype': 'torch.float64',
        'maximum_forward_passes': MAX_PAIRS, 'generator_calls': 0,
        'eligible_abstracts': len(fixture['pairs']),
        'excluded_overlength_abstracts': len(fixture['excluded_pairs']),
        'max_input_tokens': MAX_LENGTH, 'truncation': False,
        'model_file_sha256': model_hashes,
        'source_sha256': {str(path): digest(path) for path in SOURCES},
        'freeze_tag': TAG,
    }


def validate_calls(fixture, calls):
    if [call['pair_id'] for call in calls] != [p['pair_id'] for p in fixture['pairs']]:
        raise ValueError('Incomplete or reordered complete-abstract calls')
    for pair, call in zip(fixture['pairs'], calls):
        if (call['premise'], call['hypothesis'], call['input_tokens']) != (
                pair['premise'], pair['hypothesis'], pair['input_tokens']):
            raise ValueError('Saved NLI input differs from full abstract fixture')
        logits, probabilities = call['logits'], call['probabilities']
        if (len(logits) != 3 or len(probabilities) != 3
                or not all(math.isfinite(x) for x in [*logits, *probabilities])):
            raise ValueError('Nonfinite or malformed NLI scores')
        terms = [math.exp(x-max(logits)) for x in logits]
        expected = [x/sum(terms) for x in terms]
        label = ('entailment', 'neutral', 'contradiction')[
            max(range(3), key=lambda index: logits[index])]
        if (max(abs(x-y) for x, y in zip(expected, probabilities)) > 1e-12
                or label != call['nli_label'] or LABEL_MAP[label] != call['mapped_label']
                or call['input_tokens'] != len(call['input_token_ids'])
                or call['input_tokens'] > MAX_LENGTH or call['truncated']):
            raise ValueError('Logit decision, float64 softmax or token accounting invalid')


def summarize(fixture, calls):
    validate_calls(fixture, calls)
    full = {call['pair_id']: call for call in calls}
    old = {call['pair_id']: call for call in
           (json.loads(line) for line in OLD_CALLS.read_text().splitlines())}
    cases = {case['case_id']: case for case in json.loads(CASES.read_text())['cases']}
    rows = {row['case_id']: row for row in
            (json.loads(line) for line in ROWS.read_text().splitlines())}
    links = json.loads(SENTENCE_DATA.read_text())['links']
    by_arm, ledger = {}, []
    for arm in ARMS:
        selected, exclusions = [], []
        for link in links:
            if link['arm'] != arm:
                continue
            sentence_id = link['pair_id']
            if sentence_id is None:
                exclusions.append({'case_id': link['case_id'], 'reason': link['reason']})
                continue
            full_id = fixture['sentence_to_abstract'][sentence_id]
            if full_id not in full:
                exclusions.append({'case_id': link['case_id'], 'reason': 'overlength_abstract'})
                continue
            case = cases[link['case_id']]
            baseline = rows[case['case_id']]['evaluation'][arm]['label']
            sentence = old[sentence_id]['mapped_label']
            abstract = full[full_id]['mapped_label']
            if baseline not in ('SUPPORT', 'CONTRADICT'):
                raise ValueError('Matched cited case has no saved evidence verdict')
            predictions = {'mistral': baseline, 'sentence_nli': sentence,
                           'abstract_nli': abstract,
                           'sentence_gate': baseline if sentence == baseline else 'INSUFFICIENT',
                           'abstract_gate': baseline if abstract == baseline else 'INSUFFICIENT'}
            selected.append({'case_id': case['case_id'], 'arm': arm,
                             'gold_label': case['gold_label'],
                             'sentence_pair_id': sentence_id, 'abstract_pair_id': full_id,
                             'predictions': predictions})
        policies = {}
        for name in ('mistral', 'sentence_nli', 'abstract_nli', 'sentence_gate', 'abstract_gate'):
            policies[name] = {
                'n': len(selected),
                'correct_labels': sum(r['predictions'][name] == r['gold_label'] for r in selected),
                'insufficient': sum(r['predictions'][name] == 'INSUFFICIENT' for r in selected),
                'wrong_non_abstaining': sum(r['predictions'][name] != r['gold_label']
                    and r['predictions'][name] != 'INSUFFICIENT' for r in selected),
                'by_gold_label': {label: {
                    'n': sum(r['gold_label'] == label for r in selected),
                    'correct': sum(r['gold_label'] == label and r['predictions'][name] == label
                                   for r in selected)}
                    for label in ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')},
            }
        gates = {}
        for name in ('sentence_gate', 'abstract_gate'):
            correct_baseline = [r for r in selected if r['predictions']['mistral'] == r['gold_label']]
            wrong_baseline = [r for r in selected if r['predictions']['mistral'] != r['gold_label']]
            gates[name] = {
                'correct_mistral_eligible': len(correct_baseline),
                'correct_mistral_retained': sum(r['predictions'][name] == r['predictions']['mistral']
                                               for r in correct_baseline),
                'wrong_mistral_eligible': len(wrong_baseline),
                'wrong_mistral_blocked': sum(r['predictions'][name] == 'INSUFFICIENT'
                                            for r in wrong_baseline),
            }
        transitions = Counter((r['predictions']['sentence_nli'], r['predictions']['abstract_nli'])
                              for r in selected)
        by_arm[arm] = {'matched_cases': len(selected), 'exclusions': exclusions,
                       'policies': policies, 'retention': gates,
                       'nli_transitions': [{'sentence': a, 'abstract': b, 'n': count}
                           for (a, b), count in sorted(transitions.items())]}
        ledger.extend(selected)
    return {'experiment_id': 'EXP-056', 'kind': 'matched_train_context_diagnosis',
            'new_nli_forward_passes': len(calls), 'generator_calls': 0,
            'unique_full_abstract_labels': dict(Counter(c['mapped_label'] for c in calls)),
            'arms': by_arm, 'matched_case_ledger': ledger,
            'total_pair_seconds': sum(c['latency_seconds'] for c in calls),
            'limitations': 'Selected train subset; complete-abstract decisions do not verify the original sentence alone or source truth. SciFact dev is not reused.'}


def verify_freeze(report):
    if canonical(json.loads(PREPARATION.read_text())) != canonical(report):
        raise ValueError('Sealed preparation differs from current code, data or model')
    paths = list(report['source_sha256'])
    subprocess.run(['git', 'ls-files', '--error-unmatch', '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(['git', 'rev-list', '-n', '1', TAG], text=True).strip()


def input_hashes():
    return {str(path): digest(path) for path in
            (RUN_DIR/'manifest.json', RUN_DIR/'calls.jsonl', OLD_CALLS)}


def execute(fixture, report, approval_note):
    if not approval_note or len(approval_note.strip()) < 10:
        raise ValueError('Author approval for the bounded EXP-056 control required')
    if os.environ.get('HF_HUB_OFFLINE') != '1':
        raise ValueError('HF_HUB_OFFLINE=1 required')
    freeze = verify_freeze(report)
    if RUN_DIR.exists() or SUMMARY.exists():
        raise FileExistsError('EXP-056 artifacts exist; no retry or overwrite')
    lock_path = Path('results/arena_runs/.inference.lock')
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        RUN_DIR.mkdir(parents=True, exist_ok=False)
        calls = []
        try:
            save_new(RUN_DIR/'manifest.json', {
                'experiment_id': 'EXP-056', 'started_at_utc': datetime.now(timezone.utc).isoformat(),
                'approval_note': approval_note, 'freeze_commit': freeze,
                'preparation_sha256': digest(PREPARATION), 'config': report})
            import torch
            from transformers import AutoModelForSequenceClassification
            torch.set_num_threads(THREADS)
            tok = tokenizer()
            model = AutoModelForSequenceClassification.from_pretrained(
                str(snapshot_path()), local_files_only=True, trust_remote_code=False,
                use_safetensors=True).cpu().eval()
            if (next(model.parameters()).dtype != torch.float16
                    or model.config.id2label != {0: 'entailment', 1: 'neutral', 2: 'contradiction'}):
                raise ValueError('Model precision or labels changed since EXP-055')
            with (RUN_DIR/'calls.jsonl').open('x') as raw, (RUN_DIR/'attempts.jsonl').open('x') as attempts:
                for pair in fixture['pairs']:
                    if len(calls) >= MAX_PAIRS:
                        raise ValueError('21-pass NLI budget exceeded')
                    base = {key: pair[key] for key in ('pair_id', 'premise', 'hypothesis')}
                    append_record(attempts, {**base, 'status': 'started',
                        'at_utc': datetime.now(timezone.utc).isoformat()})
                    started = time.perf_counter()
                    try:
                        encoded = tok(pair['premise'], pair['hypothesis'],
                                      truncation=False, return_tensors='pt')
                        tokens = encoded['input_ids'][0].tolist()
                        if len(tokens) != pair['input_tokens'] or len(tokens) > MAX_LENGTH:
                            raise ValueError('Full input exceeds frozen token limit')
                        with torch.inference_mode():
                            logits = model(**encoded).logits[0].cpu()
                            probabilities = torch.softmax(logits.to(torch.float64), -1)
                        label = model.config.id2label[int(torch.argmax(logits))]
                    except BaseException as exc:
                        append_record(attempts, {**base, 'status': 'failed',
                            'error_type': type(exc).__name__, 'error': str(exc)})
                        raise
                    call = {**base, 'input_token_ids': tokens, 'input_tokens': len(tokens),
                            'attention_mask': encoded['attention_mask'][0].tolist(),
                            'truncated': False, 'logits': logits.tolist(),
                            'logits_dtype': str(logits.dtype),
                            'probabilities': probabilities.tolist(),
                            'probabilities_dtype': str(probabilities.dtype),
                            'nli_label': label, 'mapped_label': LABEL_MAP[label],
                            'latency_seconds': time.perf_counter()-started}
                    append_record(raw, call)
                    calls.append(call)
                    print(f'EXP-056: {len(calls)}/{MAX_PAIRS} complete abstracts', flush=True)
            result = summarize(fixture, calls)
            result['input_sha256'] = input_hashes()
            save_new(SUMMARY, result)
            save_new(RUN_DIR/'complete.json', {'sha256': {str(path): digest(path)
                for path in (SUMMARY, RUN_DIR/'manifest.json', RUN_DIR/'calls.jsonl', RUN_DIR/'attempts.jsonl')}})
        except BaseException as exc:
            save_new(RUN_DIR/'failure.json', {'status': 'incomplete',
                'completed_nli_pairs': len(calls), 'error_type': type(exc).__name__,
                'error': str(exc), 'automatic_resume': False})
            raise


def check(fixture, report):
    freeze = verify_freeze(report)
    manifest = json.loads((RUN_DIR/'manifest.json').read_text())
    if (manifest['freeze_commit'], manifest['preparation_sha256']) != (freeze, digest(PREPARATION)):
        raise ValueError('Run manifest differs from frozen preparation')
    for path, expected in json.loads((RUN_DIR/'complete.json').read_text())['sha256'].items():
        if digest(path) != expected:
            raise ValueError('Completed artifact hash mismatch')
    calls = [json.loads(line) for line in (RUN_DIR/'calls.jsonl').read_text().splitlines()]
    result = summarize(fixture, calls)
    result['input_sha256'] = input_hashes()
    if canonical(result) != canonical(json.loads(SUMMARY.read_text())):
        raise ValueError('Processed result differs from raw replay')
    print('EXP-056 frozen raw-to-summary replay verified; new inference: 0')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    for name in ('prepare', 'seal', 'execute', 'check'):
        modes.add_argument('--'+name, action='store_true')
    parser.add_argument('--approval-note')
    args = parser.parse_args()
    if args.approval_note and not args.execute:
        parser.error('--approval-note only valid with --execute')
    if args.prepare:
        save_new(DATA, rebuilt_fixture())
        print('EXP-056 full abstract fixture saved; new inference: 0')
        return
    fixture, report = preflight()
    if args.seal:
        save_new(PREPARATION, report)
        print('EXP-056 preflight sealed; new inference: 0')
    elif args.execute:
        execute(fixture, report, args.approval_note)
    elif args.check:
        check(fixture, report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
