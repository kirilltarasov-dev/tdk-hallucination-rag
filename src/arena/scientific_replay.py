"""Portable, read-only presentation checks for the frozen EXP-057 archive.

No model imports or calls. This validates saved decisions and provenance, not
tokenizer replay, source credibility, or new experimental effectiveness.
"""
import copy
import hashlib
import json
import math
from pathlib import Path

from src.verification.compact_evidence_choice import interpret_choice

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = 'data/healthver/exp057_transfer_cases.json'
SUMMARY = 'results/processed/exp057_summary.json'
GENERATOR = 'results/raw/exp057/generator.jsonl'
NLI = 'results/raw/exp057/nli.jsonl'
MANIFEST = 'results/raw/exp057/manifest.json'
PINNED = {
    FIXTURE: '73c4763b085082d2a3108d8f31608f3efdb3e76cffeb775e7c96f7763c148e75',
    SUMMARY: '87f61e14d8dd33dcdb37d43b562ed14f281558b058847b62f295d16971ebd438',
    GENERATOR: '43d15c69695d64678c260e8f78f1feb8bf2d6a191f1026ac17d2f952faa32f6d',
    NLI: '732b8f002280a5d6a557acf4a9dcad9bb687cee1fd90db8e32189ff78a042c91',
    MANIFEST: 'd7af3281202309d831439a42884aea9d22b6dee2be6672bd0e343367d191cb77',
}
NLI_LABELS = ('SUPPORT', 'INSUFFICIENT', 'CONTRADICT')
OUTCOMES = {
    'correct_retained': 'Correct decision retained',
    'correct_withheld': 'Correct decision withheld',
    'wrong_withheld': 'Wrong decision withheld',
    'wrong_retained': 'Wrong decision retained',
    'baseline_abstention': 'Baseline already abstained',
}


def gate_trace(baseline, nli):
    """Apply the archived agreement rule without access to benchmark labels."""
    if baseline not in NLI_LABELS or nli not in NLI_LABELS:
        raise ValueError('Unknown evidence label')
    if baseline == 'INSUFFICIENT':
        return {'label': 'INSUFFICIENT', 'branch': 'BASELINE_ABSTAINED',
                'explanation': 'Mistral already abstained. The gate never introduces a new assertion.'}
    if baseline == nli:
        return {'label': baseline, 'branch': 'DECISIVE_AGREEMENT',
                'explanation': 'Both models chose the same decisive label, so the gate retained it.'}
    return {'label': 'INSUFFICIENT', 'branch': 'MODEL_DISAGREEMENT',
            'explanation': ('Mistral chose '+baseline+' and DeBERTa chose '+nli+
                            '. The agreement rule therefore withheld the Mistral decision.')}


def build_case(case, generator, nli, ledger):
    if any(row['case_id'] != case['case_id'] for row in (generator, nli, ledger)):
        raise ValueError('Scientific case identity mismatch')
    documents = case['documents']
    if len(documents) != 1 or len(next(iter(documents.values()))) != 1:
        raise ValueError('Expected one complete evidence passage')
    passage = next(iter(documents.values()))[0]
    if (nli['premise'] != passage or nli['hypothesis'] != case['claim']
            or nli['truncated'] or nli['input_tokens'] > 512):
        raise ValueError('NLI input differs from the complete claim/passage pair')
    parsed = interpret_choice(generator['output'], case['claim'], documents)
    logits = nli['logits']
    probabilities = nli['probabilities']
    if (len(logits) != 3 or len(probabilities) != 3
            or not all(math.isfinite(v) for v in [*logits, *probabilities])):
        raise ValueError('Invalid NLI scores')
    terms = [math.exp(v-max(logits)) for v in logits]
    expected = [v/sum(terms) for v in terms]
    label = NLI_LABELS[max(range(3), key=lambda i: logits[i])]
    if (nli['mapped_label'] != label
            or any(abs(a-b) > 1e-12 for a, b in zip(expected, probabilities))):
        raise ValueError('NLI scores or argmax label mismatch')
    trace = gate_trace(parsed['label'], label)
    expected_ledger = {'case_id': case['case_id'], 'cluster': case['cluster'],
                       'gold': case['gold_label'], 'baseline': parsed['label'],
                       'nli': label, 'gate': trace['label'], 'generator_valid': True,
                       'nli_overlength': False}
    if ledger != expected_ledger:
        raise ValueError('Archived ledger differs from saved-call replay')
    if parsed['label'] == 'INSUFFICIENT':
        outcome = 'baseline_abstention'
    else:
        correctness = 'correct' if parsed['label'] == case['gold_label'] else 'wrong'
        outcome = correctness+('_withheld' if trace['label'] == 'INSUFFICIENT' else '_retained')
    return {'case_id': case['case_id'], 'claim': case['claim'],
            'source_id': next(iter(documents)), 'passage': passage,
            'gold_label': case['gold_label'], 'baseline': parsed['label'],
            'nli': label, 'final': trace['label'], 'gate_trace': trace,
            'citation': parsed, 'outcome': outcome,
            'nli_probabilities': dict(zip(NLI_LABELS, probabilities)),
            'original_fixture': copy.deepcopy(case),
            'original_generator_call': copy.deepcopy(generator),
            'original_nli_call': copy.deepcopy(nli), 'original_ledger_row': copy.deepcopy(ledger)}


def load_scientific_archive(root=ROOT):
    root = Path(root)
    # Parse the exact bytes whose hashes passed, avoiding a second unverified read.
    data = {}
    for name, expected in PINNED.items():
        raw = (root/name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f'Scientific archive failed integrity check: {name}')
        data[name] = ([json.loads(line) for line in raw.splitlines()]
                      if name.endswith('.jsonl') else json.loads(raw))
    cases = data[FIXTURE]['cases']
    identities = [c['case_id'] for c in cases]
    if len(identities) != 204 or len(set(identities)) != 204:
        raise ValueError('Expected 204 unique scientific cases')
    for rows in (data[GENERATOR], data[NLI], data[SUMMARY]['ledger']):
        if [r['case_id'] for r in rows] != identities:
            raise ValueError('Scientific archive is incomplete or reordered')
    records = [build_case(*rows) for rows in zip(
        cases, data[GENERATOR], data[NLI], data[SUMMARY]['ledger'])]
    return {'cases': records, 'summary': data[SUMMARY], 'manifest': data[MANIFEST]}


def export_scientific_case(case, manifest):
    return json.dumps({'artifact_type': 'arena_recorded_scientific_case',
                       'experiment_id': 'EXP-057', 'mode': 'recorded_replay',
                       'new_model_calls': 0, 'source_sha256': PINNED,
                       'scope': 'Archived supplied-evidence classification; benchmark-relative outcomes, '
                                'not source truth, a symbolic proof or fresh validation.',
                       'manifest': manifest, 'case': case}, indent=2, ensure_ascii=False)
