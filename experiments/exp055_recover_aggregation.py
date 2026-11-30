"""Audit EXP-055 float16 probabilities and recover aggregation without inference.

Frozen experiment code and raw records remain unchanged. Only derived copies
use float64 softmax so the original aggregation sanity check can run.
"""
import argparse
import json
import math
from pathlib import Path

import torch

from experiments.exp046_evaluation import canonical, digest, save_new
from experiments.exp055_independent_nli import (
    PREPARATION, RUN_DIR, preflight, summarize, verify_freeze,
)

SUMMARY = Path('results/processed/exp055_recovered_summary.json')
AUDIT = Path('results/processed/exp055_probability_recovery.json')
RECEIPT = Path('results/processed/exp055_recovery_manifest.json')
SCRIPT = Path('experiments/exp055_recover_aggregation.py')
RAW = [RUN_DIR/name for name in
       ('manifest.json', 'calls.jsonl', 'attempts.jsonl', 'failure.json')]


def recover_probabilities(call):
    """Require exact replay of recorded fp16 softmax; preserve logits/labels."""
    logits, probabilities = call['logits'], call['probabilities']
    if (len(logits) != 3 or len(probabilities) != 3
            or not all(math.isfinite(x) for x in [*logits, *probabilities])):
        raise ValueError('Invalid or nonfinite recorded scores')
    replayed = torch.softmax(torch.tensor(logits, dtype=torch.float16), -1).tolist()
    if replayed != probabilities:
        raise ValueError('Recorded probabilities do not exactly match fp16 softmax')
    label = ('entailment', 'neutral', 'contradiction')[
        max(range(3), key=lambda index: logits[index])]
    if label != call['nli_label']:
        raise ValueError('Recorded label differs from logit argmax')
    derived = torch.softmax(torch.tensor(logits, dtype=torch.float64), -1).tolist()
    return {**call, 'probabilities': derived}, {
        'pair_id': call['pair_id'], 'raw_probability_sum': sum(probabilities),
        'fp16_softmax_exact_match': True, 'nli_label_unchanged': True,
        'derived_float64_probabilities': derived,
    }


def build_recovery():
    prepared, report = preflight()
    freeze = verify_freeze(report)
    manifest = json.loads((RUN_DIR/'manifest.json').read_text())
    failure = json.loads((RUN_DIR/'failure.json').read_text())
    if (manifest['freeze_commit'] != freeze
            or manifest['preparation_sha256'] != digest(PREPARATION)
            or canonical(manifest['config']) != canonical(report)):
        raise ValueError('Run manifest differs from the frozen preparation')
    if (failure['completed_nli_pairs'] != 34
            or failure['error_type'] != 'ValueError'
            or failure['error'] != 'Saved NLI logits, probabilities or token count invalid'):
        raise ValueError('This recovery applies only to the complete EXP-055 aggregation failure')
    calls = [json.loads(line) for line in (RUN_DIR/'calls.jsonl').read_text().splitlines()]
    attempts = [json.loads(line) for line in (RUN_DIR/'attempts.jsonl').read_text().splitlines()]
    expected_ids = [pair['pair_id'] for pair in prepared['pairs']]
    if ([call['pair_id'] for call in calls] != expected_ids
            or [attempt['pair_id'] for attempt in attempts] != expected_ids
            or any(attempt['status'] != 'started' for attempt in attempts)):
        raise ValueError('Expected one completed call and one start record per frozen pair')
    derived, audits = [], []
    for pair, call, attempt in zip(prepared['pairs'], calls, attempts):
        if (attempt['premise'], attempt['hypothesis']) != (pair['premise'], pair['hypothesis']):
            raise ValueError('Attempt input differs from the frozen pair')
        corrected, audit = recover_probabilities(call)
        derived.append(corrected)
        audits.append(audit)
    raw_hashes = {str(path): digest(path) for path in RAW}
    result = summarize(prepared, derived)
    result['processing_status'] = 'all_34_inferences_complete_offline_aggregation_recovered'
    result['input_sha256'] = raw_hashes
    result['recovery'] = {
        'reason': 'Frozen 1e-5 probability-sum check rejected correctly rounded fp16 softmax.',
        'new_model_calls': 0, 'changed_labels': 0, 'changed_logits': 0,
        'original_raw_and_failure_preserved': True,
        'derived_probabilities_only': 'float64 softmax recomputed from saved logits',
    }
    audit_report = {'experiment_id': 'EXP-055', 'new_model_calls': 0,
                    'input_sha256': raw_hashes, 'pairs': audits,
                    'max_raw_probability_sum_error': max(
                        abs(row['raw_probability_sum']-1) for row in audits)}
    return result, audit_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result, audit = build_recovery()
    if args.check:
        receipt = json.loads(RECEIPT.read_text())
        for path, expected in receipt['sha256'].items():
            if digest(path) != expected:
                raise ValueError('Recovery artifact or source hash mismatch')
        if (canonical(json.loads(SUMMARY.read_text())) != canonical(result)
                or canonical(json.loads(AUDIT.read_text())) != canonical(audit)):
            raise ValueError('Recovered artifacts differ from offline raw replay')
        print('EXP-055 recovery replay verified; new model calls: 0')
    else:
        if any(path.exists() for path in (SUMMARY, AUDIT, RECEIPT)):
            raise FileExistsError('Recovery artifact exists; no overwrite')
        save_new(SUMMARY, result)
        save_new(AUDIT, audit)
        save_new(RECEIPT, {'experiment_id': 'EXP-055', 'new_model_calls': 0,
                          'sha256': {str(path): digest(path)
                                     for path in [*RAW, SUMMARY, AUDIT, SCRIPT]}})
        print('EXP-055 aggregation recovered from all 34 saved calls; new model calls: 0')


if __name__ == '__main__':
    main()
