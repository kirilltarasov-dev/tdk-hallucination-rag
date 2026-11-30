"""One-shot independent HealthVer transfer; default/preparation never infer."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import fcntl
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import resource
import subprocess
import time
import unicodedata

from experiments.exp046_evaluation import append_record, canonical, digest, save_new
from experiments.exp053_explicit_prompt_control import explicit_prompt
from experiments.exp055_independent_nli import (
    LABEL_MAP, MAX_LENGTH, MODEL_FILES, THREADS, snapshot_path,
)
from experiments.exp055_prepare_nli import MODEL as NLI_MODEL, REVISION as NLI_REVISION
from experiments.exp040_generated_answers import MODEL, REVISION
from src.verification.compact_evidence_choice import interpret_choice, prepare_closed_choice
from src.verification.finite_json_choice import make_mlx_logits_processor

ROOT = Path(__file__).resolve().parents[1]
TAG = 'exp057-healthver-freeze-2026-11-30'
EXTERNAL = Path('data/external/healthver')
DATA = Path('data/healthver/exp057_transfer_cases.json')
PROTOCOL = Path('docs/exp057_healthver_protocol.md')
PREPARATION = Path('results/preparation/exp057_preflight.json')
RUN_DIR = Path('results/raw/exp057')
SUMMARY = Path('results/processed/exp057_summary.json')
LABELS = ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')
GOLD = {'Supports': 'SUPPORT', 'Refutes': 'CONTRADICT', 'Neutral': 'INSUFFICIENT'}
MAX_CASES, MAX_TOKENS = 230, 64
PRIOR = sorted(p for p in Path('data/scifact').glob('exp05[0-4]*.json')
               if 'cases' in p.name or 'smoke' in p.name)
PRIOR += sorted(Path('data/scifact').glob('exp049*cases.json'))
SOURCES = [Path(__file__).relative_to(ROOT), PROTOCOL, DATA,
    *sorted(EXTERNAL.glob('*')), *PRIOR,
    Path('experiments/exp053_explicit_prompt_control.py'),
    Path('experiments/exp055_independent_nli.py'),
    Path('experiments/exp055_prepare_nli.py'),
    Path('experiments/exp040_generated_answers.py'),
    Path('experiments/exp046_evaluation.py'),
    Path('src/verification/compact_evidence_choice.py'),
    Path('src/verification/finite_json_choice.py'),
    Path('src/models/pinned_mistral.py'), Path('src/models/mistral.py'),
    Path('tests/test_exp057_healthver.py'),
    Path('requirements-nli-macos.lock'),
    Path('results/preparation/exp055_preflight.json')]


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def select_rows(rows, prior_claims, prior_evidence):
    """Label-blind greedy de-duplication, preserving a complete exclusion log."""
    seen_claims, seen_evidence, selected, skipped = set(), set(), [], []
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate dataset IDs')
    ordered = sorted(rows, key=lambda r: (
        hashlib.sha256(('EXP-057-v1|'+r['id']).encode()).hexdigest(), r['id']))
    for row in ordered:
        claim, evidence = normalized(row['claim']), normalized(row['evidence'])
        if not claim or not evidence:
            raise ValueError('Empty claim or evidence')
        reason = ('prior_claim_overlap' if claim in prior_claims else
                  'prior_evidence_overlap' if evidence in prior_evidence else
                  'duplicate_claim' if claim in seen_claims else
                  'duplicate_evidence' if evidence in seen_evidence else
                  'case_cap' if len(selected) >= MAX_CASES else None)
        if reason:
            skipped.append({'id': row['id'], 'reason': reason})
        else:
            selected.append(row)
            seen_claims.add(claim)
            seen_evidence.add(evidence)
    return selected, skipped


def prior_texts():
    claims, evidence = set(), set()
    def visit(value):
        if isinstance(value, dict):
            if isinstance(value.get('claim'), str):
                claims.add(normalized(value['claim']))
            if isinstance(value.get('documents'), dict):
                for sentences in value['documents'].values():
                    if isinstance(sentences, list) and all(isinstance(s, str) for s in sentences):
                        evidence.update(normalized(s) for s in sentences)
                        evidence.add(normalized(' '.join(sentences)))
            for item in value.values():
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
    for path in PRIOR:
        visit(json.loads(path.read_text()))
    if not claims or not evidence:
        raise ValueError('Prior-fixture overlap inventory empty')
    return claims, evidence


def rebuilt_fixture():
    manifest = json.loads((EXTERNAL/'source_manifest.json').read_text())
    for name, entry in manifest['files'].items():
        if digest(EXTERNAL/name) != entry['sha256']:
            raise ValueError('Pinned upstream bytes changed')
    with (EXTERNAL/'healthver_test.csv').open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    claims, evidence = prior_texts()
    selected, skipped = select_rows(rows, claims, evidence)
    cases = [{'case_id': 'E057-'+r['id'], 'upstream_id': r['id'],
              'claim': r['claim'], 'documents': {'H'+r['id']: [r['evidence']]},
              'gold_label': GOLD[r['label']], 'cluster': r['topic_ip'],
              'question': r['question']} for r in selected]
    return {'experiment_id': 'EXP-057', 'upstream_rows': len(rows),
            'selection': 'label-blind unique normalized claim and evidence',
            'prior_fixture_paths': [str(p) for p in PRIOR],
            'prior_claim_count': len(claims), 'prior_evidence_count': len(evidence),
            'cases': cases, 'skipped': skipped}


def prompt(case):
    value = explicit_prompt(case['claim'], case['documents'])
    return value.replace('one cited sentence', 'the cited evidence passage').replace(
        'no single sentence is decisive', 'the passage is not decisive').replace(
        'DOCUMENT SENTENCES:', 'EVIDENCE PASSAGE (index 0 denotes the entire passage):')


def premise(case):
    return next(iter(case['documents'].values()))[0]


def tokenizers():
    from transformers import AutoTokenizer
    cache = Path.home()/'.cache/huggingface/hub'/('models--'+MODEL.replace('/', '--'))/'snapshots'/REVISION
    return (AutoTokenizer.from_pretrained(str(cache), local_files_only=True),
            AutoTokenizer.from_pretrained(str(snapshot_path()), local_files_only=True))


def preflight():
    if Path.cwd().resolve() != ROOT:
        raise ValueError('Run from repository root')
    fixture = json.loads(DATA.read_text())
    if fixture != rebuilt_fixture():
        raise ValueError('Fixture differs from label-blind rebuild')
    cases = fixture['cases']
    generator_tok, nli_tok = tokenizers()
    lengths, max_choice = {}, 0
    for case in cases:
        choice = prepare_closed_choice(case['claim'], case['documents'],
            lambda text: generator_tok.encode(text, add_special_tokens=False))
        if len(choice['choices']) != 3 or any(generator_tok.decode(ids) != text
                for ids, text in zip(choice['sequences'], choice['choices'])):
            raise ValueError('Closed JSON alternatives failed round-trip')
        max_choice = max(max_choice, choice['max_choice_tokens_including_eos'])
        lengths[case['case_id']] = len(nli_tok(premise(case), case['claim'],
                                              truncation=False)['input_ids'])
    if max_choice > MAX_TOKENS or not 1 <= len(cases) <= MAX_CASES:
        raise ValueError('Predeclared budget exceeded')
    model_hashes = {name: digest(snapshot_path()/name) for name in MODEL_FILES}
    if model_hashes != json.loads(Path('results/preparation/exp055_preflight.json').read_text())['model_file_sha256']:
        raise ValueError('NLI model changed since development')
    cache = Path.home()/'.cache/huggingface/hub'/('models--'+MODEL.replace('/', '--'))/'snapshots'/REVISION
    return cases, {
        'experiment_id': 'EXP-057', 'n': len(cases), 'freeze_tag': TAG,
        'generator': MODEL, 'generator_revision': REVISION,
        'nli_model': NLI_MODEL, 'nli_revision': NLI_REVISION,
        'max_generator_calls': len(cases), 'max_nli_calls': len(cases),
        'max_output_tokens': MAX_TOKENS, 'temperature': 0,
        'max_nli_tokens': MAX_LENGTH, 'nli_pair_lengths': lengths,
        'overlength_nli_cases': [k for k, v in lengths.items() if v > MAX_LENGTH],
        'n_clusters': len({c['cluster'] for c in cases}),
        'max_choice_tokens': max_choice, 'eos_token_id': generator_tok.eos_token_id,
        'runtime': {name: version(name) for name in ('mlx', 'mlx-lm', 'torch', 'transformers', 'numpy')},
        'python': platform.python_version(),
        'nli_model_file_sha256': model_hashes,
        'generator_model_file_sha256': {p.name: digest(p) for p in sorted(cache.iterdir()) if p.is_file()},
        'source_sha256': {str(p): digest(p) for p in SOURCES}}


def gate(baseline, nli):
    return baseline if baseline in LABELS[:2] and baseline == nli else 'INSUFFICIENT'


def utility(prediction, gold):
    return 0 if prediction == 'INSUFFICIENT' else (1 if prediction == gold else -1)


def policy_metrics(ledger, key):
    n = len(ledger)
    decisive = [r for r in ledger if r[key] in LABELS[:2]]
    wrong = sum(r[key] != r['gold'] for r in decisive)
    return {'n': n, 'correct_labels': sum(r[key] == r['gold'] for r in ledger),
            'correct_decisive': len(decisive)-wrong, 'wrong_decisive': wrong,
            'insufficient': sum(r[key] == 'INSUFFICIENT' for r in ledger),
            'coverage': len(decisive)/n,
            'released_error_risk': wrong/len(decisive) if decisive else None,
            'mean_utility': sum(utility(r[key], r['gold']) for r in ledger)/n,
            'confusion': {gold: dict(Counter(r[key] for r in ledger if r['gold'] == gold))
                          for gold in LABELS}}


def analysis(ledger, invalid=0):
    import numpy as np
    n = len(ledger)
    if not n:
        raise ValueError('Empty analysis')
    correct = [r for r in ledger if r['baseline'] in LABELS[:2] and r['baseline'] == r['gold']]
    wrong = [r for r in ledger if r['baseline'] in LABELS[:2] and r['baseline'] != r['gold']]
    retained = sum(r['gate'] == r['baseline'] for r in correct)
    blocked = sum(r['gate'] == 'INSUFFICIENT' for r in wrong)
    ratio = retained/len(correct) if correct else None
    clusters = sorted({r['cluster'] for r in ledger})
    sums = np.array([sum(utility(r['gate'], r['gold'])-utility(r['baseline'], r['gold'])
                        for r in ledger if r['cluster'] == c) for c in clusters], dtype=float)
    sizes = np.array([sum(r['cluster'] == c for r in ledger) for c in clusters])
    rng = np.random.default_rng(57019)
    draws = rng.integers(0, len(clusters), size=(10000, len(clusters)))
    boot = sums[draws].sum(axis=1)/sizes[draws].sum(axis=1)
    ci = np.quantile(boot, [0.025, 0.975]).tolist()
    mean = float(sums.sum()/n)
    status = ('INCONCLUSIVE' if invalid or not correct or len(clusters) < 10 else
              'NOT_PASS' if ratio < .80 or ci[1] <= 0 else
              'PASS' if mean > 0 and ci[0] > 0 else 'INCONCLUSIVE')
    wilson = None
    if correct:
        z, m = 1.959963984540054, len(correct)
        center = (ratio+z*z/(2*m))/(1+z*z/m)
        half = z*math.sqrt(ratio*(1-ratio)/m+z*z/(4*m*m))/(1+z*z/m)
        wilson = [center-half, center+half]
    return {'n': n, 'screen': status, 'invalid_generator_outputs': invalid,
            'question_clusters': len(clusters),
            'policies': {key: policy_metrics(ledger, key) for key in ('baseline', 'gate', 'nli')},
            'correct_decisive_baseline': len(correct), 'correct_decisive_retained': retained,
            'correct_decisive_retention': ratio, 'retention_wilson_descriptive_95': wilson,
            'wrong_decisive_baseline': len(wrong), 'wrong_decisive_blocked': blocked,
            'paired_utility_difference': mean, 'cluster_bootstrap_95': ci,
            'bootstrap_replicates': 10000, 'bootstrap_seed': 57019}


def replay(cases, gen_calls, nli_calls, report):
    if [c['case_id'] for c in gen_calls] != [c['case_id'] for c in cases]:
        raise ValueError('Incomplete/reordered generator log')
    eligible = [c for c in cases if report['nli_pair_lengths'][c['case_id']] <= MAX_LENGTH]
    if [c['case_id'] for c in nli_calls] != [c['case_id'] for c in eligible]:
        raise ValueError('Incomplete/reordered NLI log')
    gen_tok, nli_tok = tokenizers()
    nli_by_id = dict(zip([c['case_id'] for c in nli_calls], nli_calls))
    ledger, invalid = [], 0
    for case, call in zip(cases, gen_calls):
        chat = gen_tok.apply_chat_template([{'role': 'user', 'content': prompt(case)}],
                                          tokenize=False, add_generation_prompt=True)
        ids = gen_tok.encode(chat, add_special_tokens=not chat.startswith(gen_tok.bos_token))
        if (call['prompt'] != prompt(case) or call['chat_prompt'] != chat
                or call['input_token_ids'] != ids or call['input_tokens'] != len(ids)
                or call['output_tokens'] > MAX_TOKENS or call['max_tokens'] != MAX_TOKENS):
            raise ValueError('Saved generator input or cap mismatch')
        choice = prepare_closed_choice(case['claim'], case['documents'],
            lambda text: gen_tok.encode(text, add_special_tokens=False))
        valid = (call['output'] in choice['choices'] and
                 tuple(call['generated_token_ids']) in choice['sequences'] and
                 gen_tok.decode(call['generated_token_ids'], skip_special_tokens=True) == call['output'])
        if valid:
            baseline = interpret_choice(call['output'], case['claim'], case['documents'])['label']
        else:
            invalid += 1
            baseline = 'INSUFFICIENT'
        nli = nli_by_id.get(case['case_id'])
        if nli:
            tokens = nli_tok(premise(case), case['claim'], truncation=False)['input_ids']
            logits = nli['logits']
            if len(logits) != 3 or not all(math.isfinite(x) for x in logits):
                raise ValueError('Invalid logits')
            terms = [math.exp(x-max(logits)) for x in logits]
            probabilities = [v/sum(terms) for v in terms]
            label = ('SUPPORT', 'INSUFFICIENT', 'CONTRADICT')[max(range(3), key=lambda i: logits[i])]
            if (nli['premise'] != premise(case) or nli['hypothesis'] != case['claim']
                    or nli['input_token_ids'] != tokens or nli['input_tokens'] != len(tokens)
                    or len(tokens) > MAX_LENGTH or nli['truncated']
                    or len(nli['probabilities']) != 3
                    or not all(math.isfinite(v) for v in nli['probabilities'])
                    or max(abs(a-b) for a, b in zip(probabilities, nli['probabilities'])) > 1e-12
                    or nli['mapped_label'] != label):
                raise ValueError('NLI input, probability or decision mismatch')
        else:
            label = 'INSUFFICIENT'
        ledger.append({'case_id': case['case_id'], 'cluster': case['cluster'],
            'gold': case['gold_label'], 'baseline': baseline, 'nli': label,
            'gate': gate(baseline, label), 'generator_valid': valid,
            'nli_overlength': nli is None})
    return {'experiment_id': 'EXP-057', 'kind': 'prospective_external_supplied_evidence_transfer',
            **analysis(ledger, invalid), 'ledger': ledger,
            'resources': {'generator_calls': len(gen_calls), 'nli_forward_passes': len(nli_calls),
                'generator_seconds': sum(c['latency_seconds'] for c in gen_calls),
                'nli_seconds': sum(c['latency_seconds'] for c in nli_calls),
                'generator_input_tokens': sum(c['input_tokens'] for c in gen_calls),
                'generator_output_tokens': sum(c['output_tokens'] for c in gen_calls),
                'nli_input_tokens': sum(c['input_tokens'] for c in nli_calls),
                'peak_MLX_process_memory_GB': max(c['peak_memory_GB'] for c in gen_calls)},
            'overlength_nli_cases': report['overlength_nli_cases'],
            'limitations': 'Selected HealthVer test subset; supplied evidence only; no retrieval or source truth test; not a general hallucination-rate measurement. Test data now spent.'}


def verify_freeze(report):
    if json.loads(PREPARATION.read_text()) != report:
        raise ValueError('Sealed preparation mismatch')
    paths = list(report['source_sha256'])
    subprocess.run(['git', 'ls-files', '--error-unmatch', '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *paths],
                   check=True, stdout=subprocess.DEVNULL)
    return subprocess.check_output(['git', 'rev-list', '-n', '1', TAG], text=True).strip()


def generate_all(cases, report):
    from mlx_lm import stream_generate
    from mlx_lm.sample_utils import make_sampler
    from src.models.pinned_mistral import PinnedMistralModel
    started = time.perf_counter()
    model = PinnedMistralModel(MODEL, REVISION)
    load_seconds = time.perf_counter()-started
    with (RUN_DIR/'generator.jsonl').open('x') as log, (RUN_DIR/'generator_attempts.jsonl').open('x') as attempts:
        for index, case in enumerate(cases):
            chat = model.tokenizer.apply_chat_template([{'role': 'user', 'content': prompt(case)}],
                                                       tokenize=False, add_generation_prompt=True)
            ids = model.tokenizer.encode(chat, add_special_tokens=not chat.startswith(model.tokenizer.bos_token))
            choice = prepare_closed_choice(case['claim'], case['documents'],
                lambda text: model.tokenizer.encode(text, add_special_tokens=False))
            processor = make_mlx_logits_processor(len(ids), choice['sequences'], report['eos_token_id'])
            base = {'case_id': case['case_id'], 'prompt': prompt(case), 'chat_prompt': chat,
                    'input_token_ids': ids, 'max_tokens': MAX_TOKENS}
            append_record(attempts, {**base, 'status': 'started',
                                     'at_utc': datetime.now(timezone.utc).isoformat()})
            started = time.perf_counter()
            chunks, tokens, last = [], [], None
            try:
                for chunk in stream_generate(model.model, model.tokenizer, prompt=ids,
                        max_tokens=MAX_TOKENS, sampler=make_sampler(temp=0.0), logits_processors=[processor]):
                    chunks.append(chunk.text)
                    if chunk.finish_reason != 'stop':
                        tokens.append(int(chunk.token))
                    last = chunk
                if last is None:
                    raise RuntimeError('No generator events')
            except BaseException as exc:
                append_record(attempts, {**base, 'status': 'failed', 'partial_output': ''.join(chunks),
                                         'error_type': type(exc).__name__, 'error': str(exc)})
                raise
            append_record(log, {**base, 'output': ''.join(chunks), 'generated_token_ids': tokens,
                'finish_reason': last.finish_reason, 'input_tokens': last.prompt_tokens,
                'output_tokens': last.generation_tokens, 'latency_seconds': time.perf_counter()-started,
                'peak_memory_GB': last.peak_memory, 'model_load_seconds': load_seconds})
            print(f'EXP-057 generator {index+1}/{len(cases)}', flush=True)


def nli_all(cases, report):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    torch.set_num_threads(THREADS)
    tok = AutoTokenizer.from_pretrained(str(snapshot_path()), local_files_only=True)
    started = time.perf_counter()
    model = AutoModelForSequenceClassification.from_pretrained(str(snapshot_path()),
        local_files_only=True, trust_remote_code=False, use_safetensors=True).cpu().eval()
    load_seconds = time.perf_counter()-started
    if next(model.parameters()).dtype != torch.float16 or model.config.id2label != {
            0: 'entailment', 1: 'neutral', 2: 'contradiction'}:
        raise ValueError('NLI model precision or labels differ from development')
    eligible = [c for c in cases if report['nli_pair_lengths'][c['case_id']] <= MAX_LENGTH]
    with (RUN_DIR/'nli.jsonl').open('x') as log, (RUN_DIR/'nli_attempts.jsonl').open('x') as attempts:
        for index, case in enumerate(eligible):
            base = {'case_id': case['case_id'], 'premise': premise(case), 'hypothesis': case['claim']}
            append_record(attempts, {**base, 'status': 'started',
                                     'at_utc': datetime.now(timezone.utc).isoformat()})
            started = time.perf_counter()
            encoded = tok(premise(case), case['claim'], truncation=False, return_tensors='pt')
            tokens = encoded['input_ids'][0].tolist()
            if len(tokens) != report['nli_pair_lengths'][case['case_id']] or len(tokens) > MAX_LENGTH:
                raise ValueError('NLI complete input exceeds cap or changed')
            with torch.inference_mode():
                logits = model(**encoded).logits[0].cpu()
                probabilities = torch.softmax(logits.to(torch.float64), -1)
            label = model.config.id2label[int(torch.argmax(logits))]
            append_record(log, {**base, 'input_token_ids': tokens, 'input_tokens': len(tokens),
                'attention_mask': encoded['attention_mask'][0].tolist(), 'truncated': False,
                'logits': logits.tolist(), 'logits_dtype': str(logits.dtype),
                'probabilities': probabilities.tolist(), 'probabilities_dtype': str(probabilities.dtype),
                'mapped_label': LABEL_MAP[label], 'latency_seconds': time.perf_counter()-started,
                'model_load_seconds': load_seconds})
            print(f'EXP-057 NLI {index+1}/{len(eligible)}', flush=True)


def load_calls(name):
    return [json.loads(line) for line in (RUN_DIR/name).read_text().splitlines()]


def execute(cases, report, approval_note):
    if not approval_note or os.environ.get('HF_HUB_OFFLINE') != '1':
        raise ValueError('Execution requires recorded author instruction and offline weights')
    freeze = verify_freeze(report)
    if RUN_DIR.exists() or SUMMARY.exists():
        raise FileExistsError('No overwrite or retry')
    with Path('results/arena_runs/.inference.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        RUN_DIR.mkdir(parents=True, exist_ok=False)
        try:
            save_new(RUN_DIR/'manifest.json', {'experiment_id': 'EXP-057',
                'started_at_utc': datetime.now(timezone.utc).isoformat(),
                'approval_note': approval_note, 'freeze_commit': freeze,
                'preparation_sha256': digest(PREPARATION), 'config': report})
            started = time.perf_counter()
            generate_all(cases, report)
            import gc
            import mlx.core as mx
            gc.collect()
            mx.clear_cache()
            nli_all(cases, report)
            save_new(RUN_DIR/'runtime.json', {'total_phase_seconds': time.perf_counter()-started,
                'whole_process_peak_rss_bytes_macos': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                'memory_scope': 'cumulative process high-water mark, not incremental verifier memory'})
            result = replay(cases, load_calls('generator.jsonl'), load_calls('nli.jsonl'), report)
            result['raw_sha256'] = {str(p): digest(p) for p in sorted(RUN_DIR.iterdir())}
            save_new(SUMMARY, result)
            save_new(RUN_DIR/'complete.json', {'sha256': {str(p): digest(p)
                     for p in [*sorted(RUN_DIR.iterdir()), SUMMARY]}})
            print(json.dumps({k: result[k] for k in ('n', 'screen', 'correct_decisive_retention',
                'paired_utility_difference', 'cluster_bootstrap_95')}, indent=2))
        except BaseException as exc:
            save_new(RUN_DIR/'failure.json', {'status': 'incomplete',
                'error_type': type(exc).__name__, 'error': str(exc), 'automatic_resume': False})
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    for name in ('prepare', 'seal', 'execute', 'check'):
        modes.add_argument('--'+name, action='store_true')
    parser.add_argument('--approval-note')
    args = parser.parse_args()
    if args.prepare:
        fixture = rebuilt_fixture()
        save_new(DATA, fixture)
        print(f'EXP-057: {len(fixture["cases"])} label-blind cases prepared; zero inference')
        return
    cases, report = preflight()
    if args.seal:
        save_new(PREPARATION, report)
        print('EXP-057 preflight sealed; zero inference')
    elif args.execute:
        execute(cases, report, args.approval_note)
    elif args.check:
        freeze = verify_freeze(report)
        manifest = json.loads((RUN_DIR/'manifest.json').read_text())
        if (manifest['freeze_commit'], manifest['preparation_sha256']) != (freeze, digest(PREPARATION)):
            raise ValueError('Manifest mismatch')
        for path, expected in json.loads((RUN_DIR/'complete.json').read_text())['sha256'].items():
            if digest(path) != expected:
                raise ValueError('Completed artifact hash mismatch')
        result = replay(cases, load_calls('generator.jsonl'), load_calls('nli.jsonl'), report)
        result['raw_sha256'] = {str(p): digest(p) for p in sorted(RUN_DIR.iterdir())
                               if p.name != 'complete.json'}
        if canonical(result) != canonical(json.loads(SUMMARY.read_text())):
            raise ValueError('Summary differs from raw replay')
        print('EXP-057 frozen raw-to-summary replay verified; zero new inference')
    else:
        print(json.dumps({k: v for k, v in report.items() if 'sha256' not in k and k != 'nli_pair_lengths'}, indent=2))


if __name__ == '__main__':
    main()
