"""Behavioral controls for a pinned provenance boundary, not truth tests."""
import hashlib
import json
import unittest

from src.verification.source_provenance_candidate import (
    VERSION, ManifestError, attest_documents, corroboration_decision,
    release, sha256_text,
)
from src.verification.release_policy import ABSTENTION

QUESTION = 'Who won the 2301 Aldora Beacon Prize?'
WINNER = 'Aven Cranes'
SUPPORT = WINNER + ' won the 2301 Aldora Beacon Prize.'
SUPPORT_PARAPHRASE = WINNER + ' took first place in the 2301 Aldora Beacon Prize.'


def manifest(*entries):
    raw = json.dumps({'schema_version': VERSION, 'corpus_id': 'curated-example',
                      'records': [{'source_id': sid, 'sha256': sha256_text(text),
                                   'origin_group': group, 'origin_uri': uri}
                                  for sid, text, group, uri in entries]},
                     sort_keys=True).encode()
    return raw, hashlib.sha256(raw).hexdigest()


class SourceProvenanceTests(unittest.TestCase):
    def test_edited_and_unregistered_passages_are_not_attested(self):
        raw, pin = manifest(('D1', SUPPORT, 'publisher-a', 'https://example.org/a'))
        result = attest_documents({'D1': SUPPORT.replace('Cranes', 'Ravens'),
                                   'D2': SUPPORT}, raw, pin)
        self.assertEqual(result['accepted_documents'], {})
        self.assertEqual(result['rejected']['D1'], 'CONTENT_DIGEST_MISMATCH')
        self.assertEqual(result['rejected']['D2'], 'SOURCE_NOT_IN_PINNED_MANIFEST')
        self.assertFalse(result['factual_truth_established'])

    def test_two_distinct_registered_origins_support_a_matching_draft(self):
        raw, pin = manifest(('D1', SUPPORT, 'publisher-a', 'https://example.org/a'),
                            ('D2', SUPPORT_PARAPHRASE, 'publisher-b', 'https://example.org/b'))
        documents = {'D1': SUPPORT, 'D2': SUPPORT_PARAPHRASE}
        verified = corroboration_decision(QUESTION, documents, WINNER + ' won.', raw, pin)
        self.assertEqual(verified['verdict'], 'VERIFIED')
        self.assertEqual(release(WINNER + ' won.', verified), WINNER + ' won.')
        wrong = corroboration_decision(QUESTION, documents, 'Brelan Doves won.', raw, pin)
        self.assertEqual(wrong['verdict'], 'REFUTED')
        self.assertEqual(release('Brelan Doves won.', wrong), ABSTENTION)

    def test_duplicate_copies_from_one_origin_do_not_count_as_corroboration(self):
        raw, pin = manifest(('D1', SUPPORT, 'same-paper', 'https://example.org/a'),
                            ('D2', SUPPORT, 'same-paper', 'https://example.org/a-copy'))
        decision = corroboration_decision(QUESTION, {'D1': SUPPORT, 'D2': SUPPORT},
                                          WINNER + ' won.', raw, pin)
        self.assertEqual(decision['rule_id'], 'INSUFFICIENT_INDEPENDENT_ORIGINS')

    def test_two_attested_false_claims_can_still_pass(self):
        # These independently pinned records assert an authored falsehood.
        # The gate has no access to authored truth and must not claim otherwise.
        false = 'Brelan Doves won the 2301 Aldora Beacon Prize.'
        false_paraphrase = 'Brelan Doves took first place in the 2301 Aldora Beacon Prize.'
        raw, pin = manifest(('D1', false, 'publisher-a', 'https://example.org/a'),
                            ('D2', false_paraphrase, 'publisher-b', 'https://example.org/b'))
        decision = corroboration_decision(QUESTION, {'D1': false, 'D2': false_paraphrase},
                                          'Brelan Doves won.', raw, pin)
        self.assertEqual(decision['verdict'], 'VERIFIED')
        self.assertFalse(decision['factual_truth_established'])

    def test_conflicting_attested_sources_block_release(self):
        other = 'Brelan Doves won the 2301 Aldora Beacon Prize.'
        raw, pin = manifest(('D1', SUPPORT, 'publisher-a', 'https://example.org/a'),
                            ('D2', other, 'publisher-b', 'https://example.org/b'))
        decision = corroboration_decision(QUESTION, {'D1': SUPPORT, 'D2': other},
                                          WINNER + ' won.', raw, pin)
        self.assertEqual(decision['verdict'], 'CONFLICT')

    def test_changed_or_malformed_manifest_fails_closed(self):
        raw, pin = manifest(('D1', SUPPORT, 'publisher-a', 'https://example.org/a'))
        with self.assertRaises(ManifestError):
            attest_documents({'D1': SUPPORT}, raw + b' ', pin)
        duplicate = (b'{"schema_version":"' + VERSION.encode() +
                     b'","schema_version":"' + VERSION.encode() +
                     b'","corpus_id":"x","records":[]}')
        with self.assertRaises(ManifestError):
            attest_documents({}, duplicate, hashlib.sha256(duplicate).hexdigest())


if __name__ == '__main__':
    unittest.main()
