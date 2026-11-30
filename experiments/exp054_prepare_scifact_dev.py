"""Select held-out SciFact dev claims without reading evidence annotations."""
import hashlib
import json
from pathlib import Path
import random

from experiments.exp049_prepare_scifact import MANIFEST, build_manifest
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives
from src.verification.source_provenance_candidate import attest_documents

DATA = Path('data/scifact/exp054_dev_heldout_cases.json')
SEED = 54030
N = 60


def build_cases(dev_projection, corpus):
    """Select by ID/text/citations and abstract length, never by gold evidence."""
    by_id = {doc['doc_id']: doc for doc in corpus}
    pool = []
    for claim in dev_projection:
        if set(claim) != {'id', 'claim', 'cited_doc_ids'}:
            raise ValueError('Dev selection received annotation-bearing fields')
        cited = claim['cited_doc_ids']
        if (not cited or len(cited) > 5
                or any(doc not in by_id or not by_id[doc]['abstract'] for doc in cited)
                or sum(len(by_id[doc]['abstract']) for doc in cited) > 25):
            continue
        pool.append({
            'case_id': f'E054-{claim["id"]}', 'source_split': 'SciFact dev',
            'claim_id': claim['id'], 'claim': claim['claim'],
            'documents': {str(doc): by_id[doc]['abstract'] for doc in cited},
            'cited_doc_ids': cited,
        })
    if len(pool) < N:
        raise ValueError('Not enough eligible dev claims under blind selection')
    rng = random.Random(SEED)
    cases = rng.sample(sorted(pool, key=lambda case: case['claim_id']), N)
    rng.shuffle(cases)
    return cases


def audit(cases, dev_projection, corpus, raw_manifest):
    if len(cases) != N or len({c['claim_id'] for c in cases}) != N:
        raise ValueError('Expected 60 unique dev claims')
    if cases != build_cases(dev_projection, corpus):
        raise ValueError('Cases differ from label-blind deterministic selection')
    manifest_hash = hashlib.sha256(raw_manifest).hexdigest()
    for case in cases:
        if any(key in case for key in ('gold_label', 'gold_rationales', 'evidence')):
            raise ValueError('Gold metadata leaked into held-out fixture')
        if len(alternatives(case['claim'], case['documents'])) > 51:
            raise ValueError('Closed choice exceeds declared cap')
        pinned = attest_documents({sid: '\n'.join(sentences)
                                   for sid, sentences in case['documents'].items()},
                                  raw_manifest, manifest_hash)
        if pinned['rejected'] or len(pinned['accepted_documents']) != len(case['documents']):
            raise ValueError('Case abstract differs from pinned SciFact corpus')
    return {'n': N, 'source_split': 'SciFact dev',
            'selection_uses_gold_annotations': False,
            'all_passages_match_pinned_corpus': True,
            'manifest_sha256': manifest_hash, 'seed': SEED, 'model_calls': 0}


def prepare():
    if DATA.exists():
        raise FileExistsError('EXP-054 held-out fixture exists; no overwrite')
    files = members(ARCHIVE.read_bytes())
    corpus = records(files['data/corpus.jsonl'])
    dev_projection = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
                      for item in records(files['data/claims_dev.jsonl'])]
    manifest = build_manifest(corpus)
    if MANIFEST.read_bytes() != manifest:
        raise ValueError('Pinned abstract registry changed')
    cases = build_cases(dev_projection, corpus)
    report = audit(cases, dev_projection, corpus, manifest)
    with DATA.open('x', encoding='utf-8') as handle:
        json.dump({'experiment_id': 'EXP-054',
                   'status': 'heldout_dev_prepared_no_inference',
                   'selection_rule': 'seeded uniform sample after citation/length eligibility; gold annotations absent',
                   'cases': cases}, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    return report


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
