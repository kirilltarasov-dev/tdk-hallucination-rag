"""Prepare a train-only SciFact development fixture and pinned source registry.

No model calls. Dev evidence labels are not read for selection or scoring.
The fixture tests claim-to-abstract evidence selection, not end-to-end RAG QA.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, build_prompt
from src.verification.source_provenance_candidate import VERSION, attest_documents, sha256_text

SEED = 49029
PER_LABEL = 20
LABELS = ('SUPPORT', 'CONTRADICT', 'INSUFFICIENT')
DATA = Path('data/scifact/exp049_train_development_cases.json')
MANIFEST = Path('data/external/scifact/source_manifest.json')


def abstract_text(doc):
    return '\n'.join(doc['abstract'])


def build_manifest(corpus):
    """Pin *every* abstract independently of case labels or model outputs."""
    payload = {
        'schema_version': VERSION,
        'corpus_id': 'SciFact pinned archive 11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be',
        'records': [
            {'source_id': str(doc['doc_id']),
             'sha256': sha256_text(abstract_text(doc)),
             'origin_group': f'S2ORC-document:{doc["doc_id"]}',
             'origin_uri': f'scifact:s2orc-id:{doc["doc_id"]}'}
            for doc in sorted(corpus, key=lambda row: row['doc_id'])
        ],
    }
    return (json.dumps(payload, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False) + '\n').encode('utf-8')


def build_cases(train, dev, corpus):
    """Sample balanced train claims without inspecting dev evidence labels."""
    rng = random.Random(SEED)
    by_id = {doc['doc_id']: doc for doc in corpus}
    dev_ids = {claim['id'] for claim in dev}
    dev_texts = {' '.join(claim['claim'].casefold().split()) for claim in dev}
    dev_documents = {doc_id for claim in dev for doc_id in claim['cited_doc_ids']}
    pools = {label: [] for label in LABELS}
    for claim in train:
        citation_ids = claim['cited_doc_ids']
        if (claim['id'] in dev_ids
                or ' '.join(claim['claim'].casefold().split()) in dev_texts
                or not citation_ids or len(citation_ids) > 5
                or set(citation_ids) & dev_documents
                or any(doc_id not in by_id or not by_id[doc_id]['abstract'] for doc_id in citation_ids)
                or sum(len(by_id[doc_id]['abstract']) for doc_id in citation_ids) > 25):
            continue
        annotated = {r['label'] for items in claim['evidence'].values() for r in items}
        if len(annotated) > 1:
            continue
        label = next(iter(annotated)) if annotated else 'INSUFFICIENT'
        if label != 'INSUFFICIENT' and not any(
                len(r['sentences']) == 1 for items in claim['evidence'].values() for r in items):
            continue
        documents = {str(doc_id): by_id[doc_id]['abstract'] for doc_id in citation_ids}
        gold = [
            {'source_id': str(doc_id), 'label': rationale['label'],
             'sentence_indices': rationale['sentences']}
            for doc_id, items in claim['evidence'].items()
            for rationale in items
        ]
        pools[label].append({
            'case_id': f'E049-{claim["id"]}', 'source_split': 'SciFact train',
            'claim_id': claim['id'], 'claim': claim['claim'],
            'documents': documents, 'gold_label': label,
            'gold_rationales': gold,
            'cited_doc_ids': citation_ids,
        })
    if any(len(pools[label]) < PER_LABEL for label in LABELS):
        raise ValueError('Insufficient disjoint training candidates')
    chosen = []
    for label in LABELS:
        chosen.extend(rng.sample(sorted(pools[label], key=lambda case: case['claim_id']),
                                 PER_LABEL))
    rng.shuffle(chosen)
    return chosen


def audit_cases(cases, corpus, dev, raw_manifest):
    if len(cases) != 60 or Counter(c['gold_label'] for c in cases) != Counter({x: 20 for x in LABELS}):
        raise ValueError('Expected 20 cases per train label')
    if len({c['claim_id'] for c in cases}) != 60:
        raise ValueError('Repeated claim')
    dev_documents = {doc_id for claim in dev for doc_id in claim['cited_doc_ids']}
    manifest_hash = hashlib.sha256(raw_manifest).hexdigest()
    for case in cases:
        if set(map(int, case['documents'])) & dev_documents:
            raise ValueError('Development document overlaps held-out dev citations')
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
                raise ValueError('Gold rationale does not map to supplied abstract')
        if 'gold_label' in build_prompt(case['claim'], case['documents']):
            raise ValueError('Gold metadata leaked into model prompt')
    return {'n': 60, 'labels': dict(Counter(c['gold_label'] for c in cases)),
            'dev_cited_doc_overlap': 0, 'all_passages_match_pinned_corpus': True,
            'manifest_sha256': manifest_hash, 'model_calls': 0,
            'scope': 'Train-only development; cited abstracts supplied; one-sentence rationale choice.'}


def prepare():
    if DATA.exists() or MANIFEST.exists():
        raise FileExistsError('EXP-049 preparation files already exist; no overwrite')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    train = records(files['data/claims_train.jsonl'])
    # Only IDs, claim strings and cited document IDs are used from the dev split.
    dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
           for item in records(files['data/claims_dev.jsonl'])]
    manifest = build_manifest(corpus)
    cases = build_cases(train, dev, corpus)
    report = audit_cases(cases, corpus, dev, manifest)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open('xb') as handle:
        handle.write(manifest)
    with DATA.open('x', encoding='utf-8') as handle:
        json.dump({'experiment_id': 'EXP-049',
                   'status': 'development_fixture_prepared_no_inference',
                   'provenance': 'SciFact train claims and cited abstracts; no dev evidence labels.',
                   'cases': cases}, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return report


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
