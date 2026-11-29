"""Finite-choice JSON constraints are a format primitive, not a V3 result."""
import unittest

from src.verification.finite_json_choice import (
    allowed_next_tokens, checked_sequences, completed_choice,
    make_mlx_logits_processor,
)


class FiniteJSONChoiceTests(unittest.TestCase):
    def test_only_exact_alternative_can_complete(self):
        sequences = ((2, 4, 7), (2, 5, 8))
        self.assertEqual(allowed_next_tokens((), sequences, 9), (2,))
        self.assertEqual(allowed_next_tokens((2,), sequences, 9), (4, 5))
        self.assertEqual(allowed_next_tokens((2, 4, 7), sequences, 9), (9,))
        self.assertTrue(completed_choice((2, 5, 8), sequences))
        self.assertFalse(completed_choice((2, 5), sequences))
        with self.assertRaises(ValueError):
            allowed_next_tokens((2, 6), sequences, 9)

    def test_json_alternatives_are_validated_before_encoding(self):
        encode = lambda value: [ord(character) for character in value]
        sequences = checked_sequences(['{"source_id":"D1"}', '{"source_id":"D2"}'], encode)
        self.assertEqual(len(sequences), 2)
        with self.assertRaises(ValueError):
            checked_sequences(['not JSON'], encode)
        with self.assertRaises(ValueError):
            checked_sequences(['{"x":1}', '{"x":1}'], encode)
        with self.assertRaises(ValueError):
            checked_sequences(['{"x":1,"x":2}'], encode)
        with self.assertRaises(ValueError):
            checked_sequences(['{"x":NaN}'], encode)

    def test_mlx_processor_masks_disallowed_logits(self):
        import mlx.core as mx
        processor = make_mlx_logits_processor(2, ((2, 4), (2, 5)), 9)
        scores = mx.zeros((1, 10))
        at_start = processor(mx.array([6, 7]), scores).tolist()[0]
        self.assertEqual(at_start[2], 0)
        self.assertLess(at_start[3], -1e8)
        at_branch = processor(mx.array([6, 7, 2]), scores).tolist()[0]
        self.assertEqual(at_branch[4], 0)
        self.assertEqual(at_branch[5], 0)
        self.assertLess(at_branch[2], -1e8)
        at_end = processor(mx.array([6, 7, 2, 4]), scores).tolist()[0]
        self.assertEqual(at_end[9], 0)
        self.assertLess(at_end[4], -1e8)

    def test_mlx_chunked_prefill_exposes_only_prompt_tail(self):
        import mlx.core as mx
        processor = make_mlx_logits_processor(6, ((2, 4), (2, 5)), 9)
        scores = mx.zeros((1, 10))
        first = processor(mx.array([7]), scores).tolist()[0]
        self.assertEqual(first[2], 0)
        second = processor(mx.array([7, 2]), scores).tolist()[0]
        self.assertEqual(second[4], 0)
        self.assertEqual(second[5], 0)
        with self.assertRaises(ValueError):
            processor(mx.array([8, 2]), scores)

    def test_mlx_unconsumed_lookahead_after_eos_is_safe(self):
        import mlx.core as mx
        processor = make_mlx_logits_processor(5, ((2, 4),), 9)
        scores = mx.zeros((1, 10))
        for history, expected in [([7], 2), ([7, 2], 4),
                                  ([7, 2, 4], 9), ([7, 2, 4, 9], 9)]:
            masked = processor(mx.array(history), scores).tolist()[0]
            self.assertEqual(masked[expected], 0)
        early_eos = make_mlx_logits_processor(5, ((2, 4),), 9)
        early_eos(mx.array([7]), scores)
        with self.assertRaises(ValueError):
            early_eos(mx.array([7, 9]), scores)


if __name__ == '__main__':
    unittest.main()
