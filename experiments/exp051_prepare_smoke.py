"""Select one fresh SciFact train claim for a technical decoder smoke."""
import json
from pathlib import Path

from experiments.exp049_prepare_scifact import MANIFEST, build_manifest
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.source_provenance_candidate import attest_documents

DATA = Path('data/scifact/exp051_integration_smoke_case.json')
PRIOR = [Path('data/scifact/exp049_train_development_cases.json'),
         Path('data/scifact/exp050_train_development_cases.json')]


def build_case(train, dev, corpus, prior_cases):
    by_id = {doc['doc_id']: doc for doc in corpus}
    excluded_claims = {case['claim_id'] for case in prior_cases}
    excluded_texts = {' '.join(case['claim'].casefold().split()) for case in prior_cases}
    excluded_docs = {int(doc) for case in prior_cases for doc in case['documents']}
    excluded_claims.update(item['id'] for item in dev)
    excluded_texts.update(' '.join(item['claim'].casefold().split()) for item in dev)
    excluded_docs.update(doc for item in dev for doc in item['cited_doc_ids'])
    for item in sorted(train, key=lambda claim: claim['id']):
        cited = item['cited_doc_ids']
        if (item['id'] in excluded_claims
                or ' '.join(item['claim'].casefold().split()) in excluded_texts
                or not cited or len(cited) > 5 or set(cited) & excluded_docs
                or any(doc not in by_id or not by_id[doc]['abstract'] for doc in cited)
                or sum(len(by_id[doc]['abstract']) for doc in cited) > 25):
            continue
        return {'experiment_id': 'EXP-051', 'purpose': 'technical_integration_smoke',
                'source_split': 'SciFact train', 'claim_id': item['id'],
                'claim': item['claim'],
                'documents': {str(doc): by_id[doc]['abstract'] for doc in cited}}
    raise ValueError('No fresh train claim available for integration smoke')


def audit(case, dev, prior_cases, raw_manifest):
    used_claims = {item['claim_id'] for item in prior_cases}
    used_docs = {sid for item in prior_cases for sid in item['documents']}
    dev_docs = {str(doc) for item in dev for doc in item['cited_doc_ids']}
    if (case['claim_id'] in used_claims or set(case['documents']) & (used_docs | dev_docs)
            or not 1 <= len(case['documents']) <= 5):
        raise ValueError('Technical smoke case is not fresh')
    from hashlib import sha256
    attested = attest_documents(
        {sid: '\n'.join(sentences) for sid, sentences in case['documents'].items()},
        raw_manifest, sha256(raw_manifest).hexdigest())
    if attested['rejected'] or len(attested['accepted_documents']) != len(case['documents']):
        raise ValueError('Technical smoke source is not pinned')
    return {'case_id': case['claim_id'], 'sources': len(case['documents']),
            'prior_claim_overlap': 0, 'prior_abstract_overlap': 0,
            'dev_abstract_overlap': 0, 'model_calls': 0}


def prepare():
    if DATA.exists():
        raise FileExistsError('EXP-051 case already exists; no overwrite')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    train = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
             for item in records(files['data/claims_train.jsonl'])]
    dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
           for item in records(files['data/claims_dev.jsonl'])]
    prior_cases = [case for path in PRIOR
                   for case in json.loads(path.read_text())['cases']]
    manifest = build_manifest(corpus)
    if MANIFEST.read_bytes() != manifest:
        raise ValueError('Pinned source registry differs from archive')
    case = build_case(train, dev, corpus, prior_cases)
    report = audit(case, dev, prior_cases, manifest)
    with DATA.open('x', encoding='utf-8') as handle:
        json.dump(case, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return report


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
