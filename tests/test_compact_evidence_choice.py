"""Closed-choice output controls without model inference or gold labels."""
import unittest

from src.verification.compact_evidence_choice import (
    UNKNOWN, alternatives, build_prompt, canonical_choice,
    interpret_choice, parse_unconstrained_choice, prepare_closed_choice,
)


class CompactEvidenceChoiceTests(unittest.TestCase):
    def setUp(self):
        self.claim = 'The treatment reduced symptoms.'
        self.documents = {'paper-A': ['The treatment reduced symptoms.',
                                       'The sample contained 52 patients.'],
                          'paper-B': ['No effect was observed.']}

    def test_options_are_bounded_and_do_not_use_gold_labels(self):
        choices = alternatives(self.claim, self.documents)
        self.assertEqual(len(choices), 7)  # One unknown plus two labels per sentence.
        self.assertEqual(choices[0], canonical_choice(UNKNOWN))
        self.assertIn(canonical_choice('CONTRADICT', 'paper-B', 0), choices)
        self.assertIn('[paper-A:1] The sample contained 52 patients.',
                      build_prompt(self.claim, self.documents))

    def test_selected_citation_is_resolved_but_not_semantically_certified(self):
        selected = canonical_choice('SUPPORT', 'paper-A', 0)
        result = interpret_choice(selected, self.claim, self.documents)
        self.assertEqual(result['source_span'], self.documents['paper-A'][0])
        self.assertTrue(result['citation_valid'])
        self.assertFalse(result['semantic_support_verified'])
        self.assertFalse(result['factual_truth_established'])
        with self.assertRaises(ValueError):
            interpret_choice('{"label":"SUPPORT","source_id":"fake","sentence_index":0}',
                             self.claim, self.documents)

    def test_unknown_and_token_budget(self):
        encode = lambda text: [ord(character) for character in text]
        prepared = prepare_closed_choice(self.claim, self.documents, encode)
        self.assertEqual(len(prepared['choices']), len(prepared['sequences']))
        self.assertEqual(prepared['max_choice_tokens_including_eos'],
                         max(len(s) for s in prepared['sequences']) + 1)
        self.assertIsNone(interpret_choice(canonical_choice(UNKNOWN),
                                           self.claim, self.documents)['source_span'])

    def test_unconstrained_json_accepts_spacing_but_rejects_extra_fields(self):
        parsed = parse_unconstrained_choice(
            '{ "label": "SUPPORT", "source_id": "paper-A", "sentence_index": 0 }',
            self.claim, self.documents)
        self.assertEqual(parsed['source_span'], self.documents['paper-A'][0])
        with self.assertRaises(ValueError):
            parse_unconstrained_choice(
                '{"label":"SUPPORT","source_id":"paper-A","sentence_index":0,"why":"guess"}',
                self.claim, self.documents)


if __name__ == '__main__':
    unittest.main()
