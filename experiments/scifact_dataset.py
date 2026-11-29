"""Acquire and audit a pinned SciFact archive; no model inference.

The train split is available for development. This module does not inspect
dev/test labels or choose cases from those splits.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile
import urllib.request

ARCHIVE = Path('data/external/scifact/data.tar.gz')
LICENSE = Path('data/external/scifact/LICENSE.md')
SOURCE_URL = 'https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz'
SOURCE_SHA256 = '11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be'
LICENSE_URL = ('https://raw.githubusercontent.com/allenai/scifact/'
               '68b98a56d93e0f9da0d2aab4e6c3294699a0f72e/LICENSE.md')
LICENSE_SHA256 = '56ee69bc639cbab8f0b2e4b67091ec5e9390aa99a1d65f0a35e4274686c9a806'
MEMBER_SHA256 = {
    'data/claims_train.jsonl': 'f4c8fa82d8bd0653a9cc8d61a6ea48c25eacea64e90af5dbf390ebb1b74372f0',
    'data/claims_dev.jsonl': '86f0435d08fdb65d1aa41d1472684f57e6e71930626497bdf4d7a9ec1a632217',
    'data/claims_test.jsonl': '558930d75215c73f84a28fe538307d6d397c9de1ec7239514cf45f80d75d2ca3',
    'data/corpus.jsonl': 'b8d6c89624cb2ed74dee8938effc4f5d8bd2086887880af8110d64be4ceade62',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def members(raw_archive):
    if digest(raw_archive) != SOURCE_SHA256:
        raise ValueError('SciFact archive differs from pinned SHA-256')
    result = {}
    with tarfile.open(fileobj=io.BytesIO(raw_archive), mode='r:gz') as archive:
        for name, expected in MEMBER_SHA256.items():
            member = archive.getmember(name)
            if not member.isfile():
                raise ValueError(f'Expected regular file: {name}')
            data = archive.extractfile(member).read()
            if digest(data) != expected:
                raise ValueError(f'Pinned member hash mismatch: {name}')
            result[name] = data
    return result


def records(raw):
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def audit(raw_archive):
    files = members(raw_archive)
    corpus = records(files['data/corpus.jsonl'])
    train = records(files['data/claims_train.jsonl'])
    doc_ids = {doc['doc_id'] for doc in corpus}
    if len(doc_ids) != len(corpus) or any(
            not isinstance(doc['title'], str) or not isinstance(doc['abstract'], list)
            or not all(isinstance(sentence, str) for sentence in doc['abstract'])
            for doc in corpus):
        raise ValueError('Corpus IDs, titles or abstract sentences malformed')
    by_id = {doc['doc_id']: doc for doc in corpus}
    labels = Counter()
    no_evidence = 0
    for claim in train:
        if not isinstance(claim['id'], int) or not isinstance(claim['claim'], str):
            raise ValueError('Training claim identity malformed')
        if not claim['evidence']:
            no_evidence += 1
        for doc_id, rationales in claim['evidence'].items():
            doc = by_id.get(int(doc_id))
            if doc is None:
                raise ValueError('Evidence references a missing corpus document')
            for rationale in rationales:
                if rationale['label'] not in ('SUPPORT', 'CONTRADICT'):
                    raise ValueError('Unknown SciFact evidence label')
                if any(type(index) is not int or index < 0 or index >= len(doc['abstract'])
                       for index in rationale['sentences']):
                    raise ValueError('Rationale sentence index outside abstract')
                labels[rationale['label']] += 1
    return {
        'source_archive_sha256': SOURCE_SHA256,
        'corpus_documents': len(corpus), 'train_claims': len(train),
        'train_claims_without_evidence': no_evidence,
        'train_rationale_labels': dict(labels),
        'dev_jsonl_lines': len(files['data/claims_dev.jsonl'].splitlines()),
        'test_jsonl_lines': len(files['data/claims_test.jsonl'].splitlines()),
        'dev_test_labels_inspected': False,
        'meaning': 'Support or contradiction relative to corpus abstracts, not independent real-world truth.',
    }


def acquire():
    if ARCHIVE.exists() or LICENSE.exists():
        raise FileExistsError('Pinned SciFact files already exist; no overwrite')
    raw = urllib.request.urlopen(SOURCE_URL, timeout=30).read()
    raw_license = urllib.request.urlopen(LICENSE_URL, timeout=15).read()
    if digest(raw_license) != LICENSE_SHA256:
        raise ValueError('Pinned SciFact license changed')
    report = audit(raw)
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with ARCHIVE.open('xb') as handle:
        handle.write(raw)
    with LICENSE.open('xb') as handle:
        handle.write(raw_license)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--acquire', action='store_true')
    args = parser.parse_args()
    if args.acquire:
        report = acquire()
    else:
        if digest(LICENSE.read_bytes()) != LICENSE_SHA256:
            raise ValueError('Local license differs from pinned source')
        report = audit(ARCHIVE.read_bytes())
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
