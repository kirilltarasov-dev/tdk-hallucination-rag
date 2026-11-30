"""Replay a disclosed, exploratory alias analysis of frozen EXP-052 outputs.

This does not change the predeclared schema score or run model inference.
"""
from collections import Counter
import argparse
import json
from pathlib import Path

from experiments.exp046_evaluation import digest, save_new

FIXTURE = Path('data/scifact/exp052_train_development_cases.json')
ROWS = Path('results/raw/exp052/cases.jsonl')
SUMMARY = Path('results/processed/exp052_summary.json')
OUTPUT = Path('results/processed/exp052_posthoc_diagnostic.json')
ALIASES = {'SUPPORTS': 'SUPPORT', 'CONTRADICTS': 'CONTRADICT'}


def diagnose():
    cases = {case['case_id']: case for case in json.loads(FIXTURE.read_text())['cases']}
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    frozen = json.loads(SUMMARY.read_text())
    if (len(rows) != 60 or len(cases) != 60
            or {row['case_id'] for row in rows} != set(cases)
            or frozen['model_calls'] != 120):
        raise ValueError('Incomplete EXP-052 artifacts')
    labels, reasons, refs, paired = Counter(), Counter(), Counter(), Counter()
    correct, rationale_hits = Counter(), Counter()
    comparable_labels = 0
    for row in rows:
        case = cases[row['case_id']]
        if row['gold_label'] != case['gold_label']:
            raise ValueError('Case label differs from frozen fixture')
        call = row['calls']['free_compact']
        if call['finish_reason'] == 'length':
            reasons['length_limited'] += 1
        try:
            payload = json.loads(call['output'])
        except ValueError:
            reasons['not_complete_json'] += 1
            mapped, payload = None, None
        else:
            if not isinstance(payload, dict):
                raise ValueError('Unexpected parseable non-object output')
            label = payload.get('label')
            labels[str(label)] += 1
            mapped = ALIASES.get(label, label)
            if label in ALIASES:
                reasons['noncanonical_label'] += 1
            if label == 'INSUFFICIENT' and (
                    payload.get('source_id') is not None
                    or payload.get('sentence_index') is not None):
                reasons['insufficient_with_nonnull_citation'] += 1
            source_id, index = payload.get('source_id'), payload.get('sentence_index')
            valid_ref = (isinstance(source_id, str)
                         and source_id in case['documents']
                         and type(index) is int
                         and 0 <= index < len(case['documents'][source_id]))
            refs[str(valid_ref).lower()] += 1
            if case['gold_label'] != 'INSUFFICIENT':
                single_gold = {(r['source_id'], r['sentence_indices'][0])
                               for r in case['gold_rationales']
                               if len(r['sentence_indices']) == 1}
                if (source_id, index) in single_gold:
                    rationale_hits['all_40_evidence_cases'] += 1
            comparable_labels += 1
            if mapped == row['evaluation']['constrained_compact']['label']:
                rationale_hits['same_label_as_constrained'] += 1
        if mapped == case['gold_label']:
            correct[case['gold_label']] += 1
        paired[(mapped == case['gold_label'],
                row['evaluation']['constrained_compact']['label_correct'])] += 1
    return {
        'experiment_id': 'EXP-052',
        'analysis': 'posthoc_exploratory_alias_diagnostic',
        'changes_predeclared_score': False,
        'model_calls': 0,
        'n': len(rows),
        'free_raw_label_counts_among_complete_json': dict(sorted(labels.items())),
        'free_failure_mechanisms': dict(sorted(reasons.items())),
        'free_literal_reference_validity_among_complete_json': dict(sorted(refs.items())),
        'alias_map': ALIASES,
        'free_alias_label_correct_by_gold': dict(sorted(correct.items())),
        'free_alias_label_correct_all_60': sum(correct.values()),
        'free_single_sentence_gold_rationale_hits_all_40': rationale_hits['all_40_evidence_cases'],
        'same_mapped_label_as_constrained_among_json': rationale_hits['same_label_as_constrained'],
        'complete_json_for_label_comparison': comparable_labels,
        'paired_alias_correctness_all_60': [
            {'free_alias_correct': free, 'constrained_correct': constrained, 'n': count}
            for (free, constrained), count in sorted(paired.items())],
        'input_sha256': {str(p): digest(p) for p in (FIXTURE, ROWS, SUMMARY)},
        'limitations': ('Aliases and correctness proxy were chosen after seeing raw outputs. '
                        'They diagnose the schema failure and cannot replace the predeclared '
                        'score or establish semantic entailment, source truth, or hallucination reduction.'),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    report = diagnose()
    if args.check:
        if json.loads(OUTPUT.read_text()) != report:
            raise ValueError('Saved posthoc diagnostic differs from raw replay')
        print('EXP-052 posthoc diagnostic replay verified; model calls: 0')
    else:
        save_new(OUTPUT, report)
        print('EXP-052 posthoc diagnostic saved; model calls: 0')
