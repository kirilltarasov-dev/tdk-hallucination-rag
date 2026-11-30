"""Select fresh SciFact train cases for an exact-enum prompt control."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

from experiments.exp049_prepare_scifact import (
    MANIFEST, build_manifest,
)
from experiments.exp052_prepare_scifact import DATA as EXP052_DATA, PRIOR as EARLIER
from experiments.exp052_prepare_scifact import SMOKE
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, build_prompt
from src.verification.source_provenance_candidate import attest_documents

DATA = Path('data/scifact/exp053_train_prompt_control_cases.json')
PRIOR = [*EARLIER, EXP052_DATA]
SEED = 53030
PER_LABEL = 10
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
            'case_id': f'E053-{claim["id"]}', 'source_split': 'SciFact train',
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
    if len(cases) != 30 or len({c['claim_id'] for c in cases}) != 30:
        raise ValueError('Expected 30 distinct train claims')
    dev_documents = {doc for claim in dev for doc in claim['cited_doc_ids']}
    manifest_hash = hashlib.sha256(raw_manifest).hexdigest()
    for case in cases:
        if set(map(int, case['documents'])) & dev_documents:
            raise ValueError('Case overlaps held-out dev citations')
        if not 1 <= len(case['documents']) <= 5:
            raise ValueError('Expected one to five cited abstracts')
        if len(alternatives(case['claim'], case['documents'])) > 51:
            raise ValueError('Closed-choice output space exceeds declared cap')
        pinned = attest_documents({sid: '\n'.join(sentences)
                                   for sid, sentences in case['documents'].items()},
                                  raw_manifest, manifest_hash)
        if pinned['rejected'] or len(pinned['accepted_documents']) != len(case['documents']):
            raise ValueError('Case abstract differs from pinned SciFact corpus')
        for rationale in case['gold_rationales']:
            if (rationale['source_id'] not in case['documents']
                    or rationale['label'] != case['gold_label']
                    or any(index >= len(case['documents'][rationale['source_id']])
                           for index in rationale['sentence_indices'])):
                raise ValueError('Gold rationale does not map to cited abstract')
        if 'gold_label' in build_prompt(case['claim'], case['documents']):
            raise ValueError('Gold metadata leaked into model prompt')
    old_ids = {case['claim_id'] for case in prior_cases} | {smoke['claim_id']}
    old_docs = {sid for case in prior_cases for sid in case['documents']} | set(smoke['documents'])
    if any(case['claim_id'] in old_ids or set(case['documents']) & old_docs for case in cases):
        raise ValueError('EXP-053 overlaps an earlier development run')
    if Counter(case['gold_label'] for case in cases) != Counter({x: 10 for x in LABELS}):
        raise ValueError('Incorrect label balance')
    return {'n': 30, 'labels': dict(Counter(c['gold_label'] for c in cases)),
            'dev_cited_doc_overlap': 0, 'all_passages_match_pinned_corpus': True,
            'manifest_sha256': manifest_hash, 'model_calls': 0,
            'scope': 'Train-only prompt control; dataset-provided cited abstracts.',
            'prior_claim_overlap': 0, 'prior_abstract_overlap': 0,
            'source_split': 'SciFact train only', 'seed': SEED}


def prepare():
    if DATA.exists():
        raise FileExistsError('EXP-053 fixture already exists; no overwrite')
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
        json.dump({'experiment_id': 'EXP-053',
                   'status': 'fresh_train_prompt_control_prepared_no_inference',
                   'provenance': 'SciFact train; claim and cited abstract IDs disjoint from EXP-049/050/051/052 and dev.',
                   'cases': cases}, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return report


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
