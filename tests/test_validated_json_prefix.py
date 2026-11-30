"""Structural controls for leading JSON validation."""
import unittest

from src.verification.compact_evidence_choice import canonical_choice
from src.verification.validated_json_prefix import validated_leading_choice


class ValidatedJsonPrefixTests(unittest.TestCase):
    def setUp(self):
        self.documents = {'D1': ['A relevant sentence.']}

    def test_keeps_choice_and_discards_following_prose(self):
        raw = ' {"source_id":"D1", "label":"SUPPORT", "sentence_index":0}\nBecause it says so.'
        result = validated_leading_choice(raw, 'A claim', self.documents)
        self.assertEqual(result['output'], canonical_choice('SUPPORT', 'D1', 0))
        self.assertTrue(result['discarded_trailing_text'])
        self.assertEqual(result['parsed']['source_span'], 'A relevant sentence.')
        self.assertFalse(result['parsed']['semantic_support_verified'])

    def test_rejects_ambiguous_or_invalid_choice(self):
        failures = [
            '{} Explanation',
            '{"label":"SUPPORT","source_id":"D1","sentence_index":0',
            '{"label":"SUPPORT","label":"SUPPORT","source_id":"D1","sentence_index":0}',
            '{"label":"SUPPORTS","source_id":"D1","sentence_index":0}',
            '{"label":"SUPPORT","source_id":"D2","sentence_index":0}',
            '{"label":"INSUFFICIENT","source_id":"D1","sentence_index":0}',
            canonical_choice('SUPPORT', 'D1', 0) + canonical_choice('SUPPORT', 'D1', 0),
        ]
        for raw in failures:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                validated_leading_choice(raw, 'A claim', self.documents)


if __name__ == '__main__':
    unittest.main()
