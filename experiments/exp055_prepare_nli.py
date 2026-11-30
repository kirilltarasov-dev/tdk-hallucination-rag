"""Prepare independent NLI premise-hypothesis pairs from saved EXP-053 calls."""
import json
from pathlib import Path

from experiments.exp046_evaluation import save_new
from src.verification.compact_evidence_choice import parse_unconstrained_choice

CASES = Path('data/scifact/exp053_train_prompt_control_cases.json')
ROWS = Path('results/raw/exp053/cases.jsonl')
DATA = Path('data/scifact/exp055_nli_development_pairs.json')
MODEL = 'MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli'
REVISION = '6f5cf0a2b59cabb106aca4c287eed12e357e90eb'
ARMS = ('free_compact', 'constrained_compact')


def build_pairs(cases, rows):
    by_id = {case['case_id']: case for case in cases}
    if len(by_id) != 30 or len(rows) != 30:
        raise ValueError('Expected complete EXP-053 train-only records')
    pairs, links = {}, []
    for row in rows:
        case = by_id[row['case_id']]
        if row['claim_id'] != case['claim_id']:
            raise ValueError('Saved claim differs from pinned fixture')
        for arm in ARMS:
            call = row['calls'][arm]
            if call['case_id'] != case['case_id'] or call['arm'] != arm:
                raise ValueError('Saved call differs from pinned case and arm')
            try:
                choice = parse_unconstrained_choice(
                    call['output'], case['claim'], case['documents'])
            except (ValueError, TypeError, KeyError):
                links.append({'case_id': case['case_id'], 'arm': arm,
                              'pair_id': None, 'reason': 'invalid_saved_output'})
                continue
            if choice['label'] == 'INSUFFICIENT':
                links.append({'case_id': case['case_id'], 'arm': arm,
                              'pair_id': None, 'reason': 'no_cited_sentence'})
                continue
            source_id, index = choice['source_id'], choice['sentence_index']
            pair_id = f'E055-{case["case_id"]}-{source_id}-{index}'
            pair = {'pair_id': pair_id, 'case_id': case['case_id'],
                    'source_id': source_id, 'sentence_index': index,
                    'premise': case['documents'][source_id][index],
                    'hypothesis': case['claim']}
            if pair_id in pairs and pairs[pair_id] != pair:
                raise ValueError('Pair ID collision')
            pairs[pair_id] = pair
            links.append({'case_id': case['case_id'], 'arm': arm,
                          'pair_id': pair_id, 'reason': 'cited_sentence'})
    return {'experiment_id': 'EXP-055',
            'status': 'train_only_nli_pairs_prepared_no_inference',
            'model': MODEL, 'revision': REVISION,
            'pairs': [pairs[key] for key in sorted(pairs)],
            'links': links}


def prepare():
    cases = json.loads(CASES.read_text())['cases']
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    prepared = build_pairs(cases, rows)
    if len(prepared['pairs']) > 60 or len(prepared['links']) != 60:
        raise ValueError('Predeclared pair budget or arm mapping violated')
    save_new(DATA, prepared)
    return {'pairs': len(prepared['pairs']), 'links': len(prepared['links']),
            'model_calls': 0}


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
