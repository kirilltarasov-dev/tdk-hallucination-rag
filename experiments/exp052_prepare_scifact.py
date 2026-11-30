"""Prepare fresh SciFact train cases for the first complete compact-output study."""
from collections import Counter
import json
from pathlib import Path
import random

from experiments.exp049_prepare_scifact import (
    MANIFEST, audit_cases as audit_scifact_cases, build_manifest,
)
from experiments.scifact_dataset import ARCHIVE, members, records

DATA = Path('data/scifact/exp052_train_development_cases.json')
PRIOR = [Path('data/scifact/exp049_train_development_cases.json'),
         Path('data/scifact/exp050_train_development_cases.json')]
SMOKE = Path('data/scifact/exp051_integration_smoke_case.json')
SEED = 52030
PER_LABEL = 20
LABELS = ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')


def build_cases(train, dev, corpus, prior_cases, smoke):
    rng = random.Random(SEED)
    by_id = {doc['doc_id']: doc for doc in corpus}
    excluded_ids = {case['claim_id'] for case in prior_cases} | {smoke['claim_id']}
    excluded_texts = {' '.join(case['claim'].casefold().split())
                      for case in prior_cases} | {' '.join(smoke['claim'].casefold().split())}
    excluded_docs = {int(doc) for case in prior_cases
                     for doc in case['documents']} | {int(doc) for doc in smoke['documents']}
    excluded_ids.update(item['id'] for item in dev)
    excluded_texts.update(' '.join(item['claim'].casefold().split()) for item in dev)
    excluded_docs.update(doc for item in dev for doc in item['cited_doc_ids'])
    pools = {label: [] for label in LABELS}
    for claim in train:
        cited = claim['cited_doc_ids']
        if (claim['id'] in excluded_ids
                or ' '.join(claim['claim'].casefold().split()) in excluded_texts
                or not cited or len(cited) > 5 or set(cited) & excluded_docs
                or any(doc not in by_id or not by_id[doc]['abstract'] for doc in cited)
                or sum(len(by_id[doc]['abstract']) for doc in cited) > 25):
            continue
        labels = {r['label'] for items in claim['evidence'].values() for r in items}
        if len(labels) > 1:
            continue
        label = next(iter(labels)) if labels else 'INSUFFICIENT'
        if label != 'INSUFFICIENT' and not any(
                len(r['sentences']) == 1 for items in claim['evidence'].values() for r in items):
            continue
        pools[label].append({
            'case_id': f'E052-{claim["id"]}', 'source_split': 'SciFact train',
            'claim_id': claim['id'], 'claim': claim['claim'],
            'documents': {str(doc): by_id[doc]['abstract'] for doc in cited},
            'gold_label': label,
            'gold_rationales': [
                {'source_id': str(doc), 'label': r['label'],
                 'sentence_indices': r['sentences']}
                for doc, items in claim['evidence'].items() for r in items],
            'cited_doc_ids': cited,
        })
    if any(len(pools[label]) < PER_LABEL for label in LABELS):
        raise ValueError('Not enough disjoint SciFact train claims')
    chosen = []
    for label in LABELS:
        chosen.extend(rng.sample(sorted(pools[label], key=lambda case: case['claim_id']),
                                 PER_LABEL))
    rng.shuffle(chosen)
    return chosen


def audit(cases, dev, corpus, prior_cases, smoke, raw_manifest):
    base = audit_scifact_cases(cases, corpus, dev, raw_manifest)
    old_ids = {case['claim_id'] for case in prior_cases} | {smoke['claim_id']}
    old_docs = {sid for case in prior_cases for sid in case['documents']} | set(smoke['documents'])
    if any(case['claim_id'] in old_ids or set(case['documents']) & old_docs for case in cases):
        raise ValueError('EXP-052 overlaps an earlier development run')
    if Counter(case['gold_label'] for case in cases) != Counter({x: 20 for x in LABELS}):
        raise ValueError('Incorrect label balance')
    return {**base, 'prior_claim_overlap': 0, 'prior_abstract_overlap': 0,
            'source_split': 'SciFact train only', 'seed': SEED}


def prepare():
    if DATA.exists():
        raise FileExistsError('EXP-052 fixture already exists; no overwrite')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    train = records(files['data/claims_train.jsonl'])
    dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
           for item in records(files['data/claims_dev.jsonl'])]
    prior_cases = [case for path in PRIOR
                   for case in json.loads(path.read_text())['cases']]
    smoke = json.loads(SMOKE.read_text())
    manifest = build_manifest(corpus)
    if MANIFEST.read_bytes() != manifest:
        raise ValueError('Pinned abstract registry changed')
    cases = build_cases(train, dev, corpus, prior_cases, smoke)
    report = audit(cases, dev, corpus, prior_cases, smoke, manifest)
    with DATA.open('x', encoding='utf-8') as handle:
        json.dump({'experiment_id': 'EXP-052',
                   'status': 'fresh_train_development_prepared_no_inference',
                   'provenance': 'SciFact train; claim and cited abstract IDs disjoint from EXP-049/050/051 and dev.',
                   'cases': cases}, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return report


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
