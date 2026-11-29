"""One-call technical gate tests with no language model inference."""
import json
import unittest

from experiments.exp051_one_call_decoder_smoke import technical_result
from experiments.exp051_prepare_smoke import DATA
from src.verification.compact_evidence_choice import alternatives


class Exp051SmokeTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(DATA.read_text())
        self.output = alternatives(self.case['claim'], self.case['documents'])[0]
        self.sequence = [ord(character) for character in self.output]
        self.call = {'output': self.output, 'generated_token_ids': self.sequence,
                     'allowed_json_texts': [self.output],
                     'allowed_token_sequences': [self.sequence],
                     'finish_reason': 'stop', 'input_tokens': 1,
                     'output_tokens': len(self.sequence)+1,
                     'latency_seconds': .01, 'peak_memory_GB': 1.0}

    def test_exact_completed_json_is_a_technical_pass_only(self):
        result = technical_result(self.case, self.call)
        self.assertEqual(result['technical_status'], 'PASS')
        self.assertFalse(result['semantic_support_verified'])
        self.assertFalse(result['factual_truth_established'])

    def test_truncation_and_wrong_tokens_fail_closed(self):
        with self.assertRaises(ValueError):
            technical_result(self.case, {**self.call, 'finish_reason': 'length'})
        with self.assertRaises(ValueError):
            technical_result(self.case, {**self.call, 'generated_token_ids': [1]})
        alternate = alternatives(self.case['claim'], self.case['documents'])[1]
        with self.assertRaises(ValueError):
            technical_result(self.case, {**self.call,
                'allowed_json_texts': [self.output, alternate],
                'allowed_token_sequences': [[ord(ch) for ch in alternate], self.sequence]})


if __name__ == '__main__':
    unittest.main()
