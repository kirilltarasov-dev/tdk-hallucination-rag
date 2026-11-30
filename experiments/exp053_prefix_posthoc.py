"""Post hoc offline replay of a leading-JSON adapter on EXP-053 raw outputs."""
import argparse
import json
from pathlib import Path

from experiments.exp046_evaluation import digest, save_new
from src.verification.validated_json_prefix import validated_leading_choice

FIXTURE = Path('data/scifact/exp053_train_prompt_control_cases.json')
ROWS = Path('results/raw/exp053/cases.jsonl')
SUMMARY = Path('results/processed/exp053_summary.json')
OUTPUT = Path('results/processed/exp053_prefix_posthoc.json')


def replay():
    cases = {case['case_id']: case for case in json.loads(FIXTURE.read_text())['cases']}
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    frozen = json.loads(SUMMARY.read_text())
    if (len(cases) != 30 or len(rows) != 30
            or {row['case_id'] for row in rows} != set(cases)
            or frozen['model_calls'] != 60):
        raise ValueError('Incomplete EXP-053 artifacts')
    schema_valid = label_correct = rationale_hits = recovered = 0
    failures = []
    for row in rows:
        case = cases[row['case_id']]
        try:
            adapted = validated_leading_choice(
                row['calls']['free_compact']['output'],
                case['claim'], case['documents'])
        except (ValueError, KeyError, TypeError) as exc:
            failures.append({'case_id': case['case_id'], 'reason': str(exc)})
            continue
        schema_valid += 1
        parsed = adapted['parsed']
        label_correct += parsed['label'] == case['gold_label']
        if case['gold_label'] != 'INSUFFICIENT':
            gold = {(r['source_id'], r['sentence_indices'][0])
                    for r in case['gold_rationales']
                    if len(r['sentence_indices']) == 1}
            rationale_hits += (parsed['source_id'], parsed['sentence_index']) in gold
        if not row['evaluation']['free_compact']['schema_valid']:
            recovered += 1
    return {
        'experiment_id': 'EXP-053',
        'analysis': 'posthoc_offline_prefix_adapter_simulation',
        'model_calls': 0, 'changes_predeclared_score': False,
        'n': len(rows), 'schema_valid': schema_valid,
        'label_correct': label_correct,
        'gold_single_sentence_rationale_hits': rationale_hits,
        'gold_single_sentence_rationale_eligible': 20,
        'recovered_predeclared_invalid_outputs': recovered,
        'failed_cases': failures,
        'input_sha256': {str(p): digest(p) for p in (FIXTURE, ROWS, SUMMARY)},
        'limitations': ('Adapter was designed after inspecting EXP-053 outputs; '
                        'this is an offline development simulation, not a prospective '
                        'experiment or an independently validated hallucination metric.'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    report = replay()
    if args.check:
        if json.loads(OUTPUT.read_text()) != report:
            raise ValueError('Saved prefix diagnostic differs from raw replay')
        print('EXP-053 prefix diagnostic replay verified; model calls: 0')
    else:
        save_new(OUTPUT, report)
        print('EXP-053 prefix diagnostic saved; model calls: 0')


if __name__ == '__main__':
    main()
