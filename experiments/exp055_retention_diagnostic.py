"""Post-run case ledger for EXP-055 retention and NLI/gold disagreement."""
import argparse
from collections import Counter
import json
from pathlib import Path

from experiments.exp046_evaluation import digest, save_new
from experiments.exp055_independent_nli import CASES, DATA, ROWS, policy_for_arm

CALLS = Path('results/raw/exp055/calls.jsonl')
RECEIPT = Path('results/processed/exp055_recovery_manifest.json')
OUTPUT = Path('results/processed/exp055_retention_diagnostic.json')


def diagnose():
    for path, expected in json.loads(RECEIPT.read_text())['sha256'].items():
        if digest(path) != expected:
            raise ValueError('Audited raw/recovery artifact changed')
    cases = {case['case_id']: case for case in json.loads(CASES.read_text())['cases']}
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    fixture = json.loads(DATA.read_text())
    links = {(link['case_id'], link['arm']): link for link in fixture['links']}
    calls = {call['pair_id']: call for call in
             (json.loads(line) for line in CALLS.read_text().splitlines())}
    ledger, arms = [], {}
    for arm in ('free_compact', 'constrained_compact'):
        confusion = Counter()
        joint_correct = joint_retained = cited_contradictions = nli_correct_contradictions = 0
        for row in rows:
            case = cases[row['case_id']]
            policy = policy_for_arm(case, row, arm, calls, links)
            gold, base = case['gold_label'], policy['baseline_label']
            nli, gate = policy['nli_label'], policy['gate_label']
            if nli is not None:
                confusion[(gold, nli)] += 1
                if gold == 'CONTRADICT':
                    cited_contradictions += 1
                    nli_correct_contradictions += nli == 'CONTRADICT'
            hit = row['evaluation'][arm]['gold_rationale_hit']
            joint = base == gold and hit is True
            joint_correct += joint
            joint_retained += joint and gate == base
            ledger.append({'case_id': case['case_id'], 'arm': arm,
                           'gold_label': gold, **policy,
                           'gold_single_sentence_rationale_hit': hit,
                           'correct_label_and_gold_rationale': joint,
                           'pair_id': links[(case['case_id'], arm)]['pair_id']})
        arms[arm] = {
            'nli_gold_confusion_on_cited_cases': [
                {'gold': gold, 'nli': nli, 'n': n}
                for (gold, nli), n in sorted(confusion.items())],
            'cited_contradiction_cases': cited_contradictions,
            'nli_correct_on_cited_contradictions': nli_correct_contradictions,
            'baseline_correct_label_and_gold_rationale': joint_correct,
            'gate_retained_correct_label_and_gold_rationale': joint_retained,
        }
    return {'experiment_id': 'EXP-055', 'analysis': 'posthoc_retention_diagnostic',
            'new_model_calls': 0, 'changes_predeclared_score': False,
            'arms': arms, 'cases': ledger,
            'input_sha256': {str(path): digest(path)
                             for path in (CASES, DATA, ROWS, CALLS, RECEIPT)}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = diagnose()
    if args.check:
        if json.loads(OUTPUT.read_text()) != result:
            raise ValueError('Retention diagnostic differs from raw replay')
        print('EXP-055 retention diagnostic replay verified; new model calls: 0')
    else:
        save_new(OUTPUT, result)
        print('EXP-055 retention diagnostic saved; new model calls: 0')
