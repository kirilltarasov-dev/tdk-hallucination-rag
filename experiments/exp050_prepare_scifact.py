"""Build fresh SciFact train cases after the interrupted EXP-049 run."""
from collections import Counter
import json
from pathlib import Path
import random

from experiments.exp049_prepare_scifact import (
    MANIFEST, audit_cases as audit_scifact_cases, build_manifest,
)
from experiments.scifact_dataset import ARCHIVE, members, records

DATA = Path('data/scifact/exp050_train_development_cases.json')
OLD = Path('data/scifact/exp049_train_development_cases.json')
SEED = 50029
PER_LABEL = 20
LABELS = ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')


def build_cases(train, dev, corpus, old_cases):
    rng = random.Random(SEED)
    by_id = {doc['doc_id']: doc for doc in corpus}
    dev_ids = {claim['id'] for claim in dev}
    dev_texts = {' '.join(claim['claim'].casefold().split()) for claim in dev}
    dev_docs = {doc for claim in dev for doc in claim['cited_doc_ids']}
    old_ids = {case['claim_id'] for case in old_cases}
    old_texts = {' '.join(case['claim'].casefold().split()) for case in old_cases}
    old_docs = {int(doc) for case in old_cases for doc in case['documents']}
    pools = {label: [] for label in LABELS}
    for claim in train:
        cited = claim['cited_doc_ids']
        normalized = ' '.join(claim['claim'].casefold().split())
        if (claim['id'] in dev_ids or claim['id'] in old_ids
                or normalized in dev_texts or normalized in old_texts
                or not cited or len(cited) > 5
                or set(cited) & (dev_docs | old_docs)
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
            'case_id': f'E050-{claim["id"]}', 'source_split': 'SciFact train',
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
        raise ValueError('Not enough disjoint fresh train claims')
    chosen = []
    for label in LABELS:
        chosen.extend(rng.sample(sorted(pools[label], key=lambda c: c['claim_id']), PER_LABEL))
    rng.shuffle(chosen)
    return chosen


def audit(cases, dev, corpus, old_cases, raw_manifest):
    base = audit_scifact_cases(cases, corpus, dev, raw_manifest)
    old_ids = {case['claim_id'] for case in old_cases}
    old_docs = {doc for case in old_cases for doc in case['documents']}
    if any(case['claim_id'] in old_ids or set(case['documents']) & old_docs for case in cases):
        raise ValueError('EXP-050 reuses a claim or abstract from EXP-049')
    if Counter(c['gold_label'] for c in cases) != Counter({x: 20 for x in LABELS}):
        raise ValueError('Incorrect fresh family balance')
    return {**base, 'exp049_claim_overlap': 0, 'exp049_abstract_overlap': 0,
            'source_split': 'SciFact train only', 'seed': SEED}


def prepare():
    if DATA.exists():
        raise FileExistsError('EXP-050 fixture already exists; no overwrite')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    train = records(files['data/claims_train.jsonl'])
    dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
           for item in records(files['data/claims_dev.jsonl'])]
    old = json.loads(OLD.read_text())['cases']
    manifest = MANIFEST.read_bytes()
    if manifest != build_manifest(corpus):
        raise ValueError('Pinned abstract registry changed')
    cases = build_cases(train, dev, corpus, old)
    report = audit(cases, dev, corpus, old, manifest)
    with DATA.open('x', encoding='utf-8') as handle:
        json.dump({'experiment_id': 'EXP-050',
                   'status': 'fresh_development_fixture_prepared_no_inference',
                   'provenance': 'SciFact train; disjoint from EXP-049 train and SciFact dev cited abstracts.',
                   'cases': cases}, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return report


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
