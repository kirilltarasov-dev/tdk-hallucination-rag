"""Replay completed EXP-048 from its sealed input list, without inference.

Unlike the frozen runner's preflight, this check permits unrelated Python
files to be added after the run. It still checks hashes of every source and
fixture that the run actually sealed, plus raw-to-summary equivalence.
"""
import json
from pathlib import Path
import subprocess

from experiments.exp048_build_cases import DATA, audit_cases, build_cases
from experiments.exp048_five_passage_development import (
    PREPARATION, RUN_DIR, SUMMARY, TAG, canonical, digest, summarize,
)


def main():
    sealed = json.loads(PREPARATION.read_text())
    if sealed['experiment_id'] != 'EXP-048' or sealed['freeze_tag'] != TAG:
        raise ValueError('Unexpected sealed experiment identity')
    for source, expected in sealed['source_sha256'].items():
        if digest(source) != expected:
            raise ValueError(f'Frozen source changed: {source}')
    frozen_commit = subprocess.check_output(
        ['git', 'rev-list', '-n', '1', TAG], text=True).strip()
    subprocess.run(['git', 'diff', '--exit-code', TAG, '--', *sealed['source_sha256']],
                   check=True, stdout=subprocess.DEVNULL)
    manifest = json.loads((RUN_DIR/'manifest.json').read_text())
    if (manifest['preparation_sha256'], manifest['freeze_commit']) != (
            digest(PREPARATION), frozen_commit):
        raise ValueError('Run manifest does not match sealed preparation')
    complete = json.loads((RUN_DIR/'complete.json').read_text())
    for path, expected in complete['sha256'].items():
        if digest(path) != expected:
            raise ValueError(f'Completed artifact hash changed: {path}')
    cases = json.loads(DATA.read_text())['cases']
    if cases != build_cases():
        raise ValueError('Fixture differs from frozen builder')
    audit_cases(cases)
    rows = [json.loads(line) for line in (RUN_DIR/'cases.jsonl').read_text().splitlines()]
    calls = [json.loads(line) for line in (RUN_DIR/'calls.jsonl').read_text().splitlines()]
    if calls != [r['calls'][stage] for r in rows for stage in ('S1', 'V3')]:
        raise ValueError('Raw call and case logs differ')
    expected = summarize(cases, rows)
    expected['input_sha256'] = {str(path): digest(path) for path in (
        RUN_DIR/'manifest.json', RUN_DIR/'cases.jsonl', RUN_DIR/'calls.jsonl')}
    if canonical(expected) != canonical(json.loads(SUMMARY.read_text())):
        raise ValueError('Processed summary differs from saved raw replay')
    print('EXP-048 sealed-source and raw-result replay verified; model calls: 0')


if __name__ == '__main__':
    main()
