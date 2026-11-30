"""Verify numerical recovery preserves decisions and rejects tampered scores."""
import unittest
import torch

from experiments.exp055_recover_aggregation import recover_probabilities


class Exp055RecoveryTests(unittest.TestCase):
    def setUp(self):
        logits = [-2.58203125, 3.748046875, -1.12109375]
        self.call = {'pair_id': 'synthetic', 'logits': logits,
                     'probabilities': torch.softmax(
                         torch.tensor(logits, dtype=torch.float16), -1).tolist(),
                     'nli_label': 'neutral', 'mapped_label': 'INSUFFICIENT'}

    def test_exact_fp16_rounding_is_recovered_without_decision_change(self):
        raw_probabilities = list(self.call['probabilities'])
        result, audit = recover_probabilities(self.call)
        self.assertGreater(abs(sum(raw_probabilities)-1), 1e-5)
        self.assertAlmostEqual(sum(result['probabilities']), 1, places=14)
        self.assertEqual(result['logits'], self.call['logits'])
        self.assertEqual(result['nli_label'], self.call['nli_label'])
        self.assertEqual(self.call['probabilities'], raw_probabilities)
        self.assertTrue(audit['fp16_softmax_exact_match'])

    def test_other_probability_errors_and_wrong_labels_are_rejected(self):
        with self.assertRaises(ValueError):
            recover_probabilities({**self.call, 'probabilities': [0.1, 0.8, 0.1]})
        with self.assertRaises(ValueError):
            recover_probabilities({**self.call, 'nli_label': 'entailment'})


if __name__ == '__main__':
    unittest.main()
