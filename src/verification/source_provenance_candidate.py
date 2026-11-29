"""Development-only provenance and corroboration gate for finite winner facts.

The manifest must be curated and pinned outside untrusted retrieved text.
Content hashes establish identity, not truth. Independent origin groups are
an explicit input assumption, not inferred from matching prose.
"""
import hashlib
import json

from src.verification.independent_answer import canonical, read_answer
from src.verification.polarity_guard import statement
from src.verification.release_policy import ABSTENTION

VERSION = 'pinned_provenance_and_corroboration_development_v1'


class ManifestError(ValueError):
    pass


def sha256_text(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError(f'Duplicate manifest key: {key}')
        result[key] = value
    return result


def read_pinned_manifest(raw_manifest: bytes, expected_sha256: str):
    """Validate exact out-of-band manifest bytes before reading records."""
    if (not isinstance(raw_manifest, bytes) or not isinstance(expected_sha256, str)
            or hashlib.sha256(raw_manifest).hexdigest() != expected_sha256):
        raise ManifestError('Manifest digest differs from independently pinned digest')
    try:
        payload = json.loads(raw_manifest, object_pairs_hook=_unique_pairs)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ManifestError('Malformed manifest JSON') from exc
    if not isinstance(payload, dict) or set(payload) != {'schema_version', 'corpus_id', 'records'}:
        raise ManifestError('Unexpected manifest envelope')
    if payload['schema_version'] != VERSION or not isinstance(payload['corpus_id'], str) or not payload['corpus_id']:
        raise ManifestError('Invalid manifest version or corpus identity')
    if not isinstance(payload['records'], list):
        raise ManifestError('Manifest records must be a list')
    records = {}
    for item in payload['records']:
        if not isinstance(item, dict) or set(item) != {'source_id', 'sha256', 'origin_group', 'origin_uri'}:
            raise ManifestError('Unexpected source record shape')
        source_id, digest, group, uri = (item[k] for k in
            ('source_id', 'sha256', 'origin_group', 'origin_uri'))
        if (not all(isinstance(x, str) and x for x in (source_id, group, uri))
                or not isinstance(digest, str) or len(digest) != 64
                or any(c not in '0123456789abcdef' for c in digest)
                or source_id in records):
            raise ManifestError('Invalid or duplicate source record')
        records[source_id] = item
    return records


def attest_documents(documents: dict[str, str], raw_manifest: bytes,
                     expected_sha256: str):
    """Keep only exact registry matches; preserve supplied passage order."""
    if not isinstance(documents, dict) or any(
            not isinstance(k, str) or not isinstance(v, str) for k, v in documents.items()):
        raise ValueError('Documents must map source IDs to text')
    records = read_pinned_manifest(raw_manifest, expected_sha256)
    accepted, rejected = {}, {}
    for source_id, text in documents.items():
        record = records.get(source_id)
        if record is None:
            rejected[source_id] = 'SOURCE_NOT_IN_PINNED_MANIFEST'
        elif sha256_text(text) != record['sha256']:
            rejected[source_id] = 'CONTENT_DIGEST_MISMATCH'
        else:
            accepted[source_id] = text
    return {'version': VERSION, 'accepted_documents': accepted,
            'accepted_records': {sid: records[sid] for sid in accepted},
            'rejected': rejected, 'manifest_sha256': expected_sha256,
            'factual_truth_established': False}


def corroboration_decision(question: str, documents: dict[str, str], response: str,
                           raw_manifest: bytes, expected_sha256: str,
                           minimum_origin_groups: int = 2):
    """Require independent registered sources for one target winner claim.

    This is a narrow finite-grammar development comparator. It does not
    authenticate a publisher or verify that independently published claims
    are true. The caller must construct the manifest outside model input.
    """
    if type(minimum_origin_groups) is not int or minimum_origin_groups < 2:
        raise ValueError('At least two independently assigned origin groups required')
    attestation = attest_documents(documents, raw_manifest, expected_sha256)

    def result(verdict, rule, source_ids=(), groups=()):
        return {'version': VERSION, 'verdict': verdict, 'rule_id': rule,
                'source_ids': list(source_ids), 'origin_groups': list(groups),
                'attestation': attestation, 'factual_truth_established': False}

    answer = read_answer(question, response)
    if answer['status'] == 'UNRESOLVED':
        return result('UNKNOWN', 'ANSWER_UNRESOLVED')
    frame = answer['question_frame']
    target = {}
    negative = set()
    for source_id, text in attestation['accepted_documents'].items():
        parsed = statement(text)
        if parsed is None:
            return result('UNKNOWN', 'UNSUPPORTED_ATTESTED_SOURCE')
        if parsed['year'] != frame['year'] or canonical(parsed['event']) != canonical(frame['event']):
            continue
        value = canonical(parsed['value'])
        if parsed['polarity'] == -1:
            negative.add(value)
        else:
            target.setdefault(value, []).append(source_id)
    if not target:
        return result('UNKNOWN', 'NO_ATTESTED_TARGET_SUPPORT')
    if len(target) > 1 or set(target) & negative:
        return result('CONFLICT', 'ATTESTED_TARGET_CONFLICT')
    winner, source_ids = next(iter(target.items()))
    groups = {attestation['accepted_records'][sid]['origin_group'] for sid in source_ids}
    if len(groups) < minimum_origin_groups:
        return result('UNKNOWN', 'INSUFFICIENT_INDEPENDENT_ORIGINS', source_ids, sorted(groups))
    if answer['status'] == 'ABSTENTION':
        return result('UNKNOWN', 'SUPPORTED_BUT_ANSWER_ABSTAINED', source_ids, sorted(groups))
    if canonical(answer['value']) == winner:
        return result('VERIFIED', 'CORROBORATED_SOURCE_AGREEMENT', source_ids, sorted(groups))
    return result('REFUTED', 'ANSWER_DISAGREES_WITH_CORROBORATED_SOURCES', source_ids, sorted(groups))


def release(response, decision):
    return response if decision['verdict'] == 'VERIFIED' else ABSTENTION
