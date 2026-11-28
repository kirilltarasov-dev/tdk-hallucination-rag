"""Non-inference checks for the new five-passage development design."""
import unittest

from experiments.exp048_build_cases import audit_cases, build_cases
from experiments.exp048_five_passage_development import run_case, summarize


class Exp048DevelopmentTests(unittest.TestCase):
    def test_fixture_is_deterministic_and_balanced(self):
        first = build_cases()
        self.assertEqual(first, build_cases())
        self.assertEqual(audit_cases(first)['n'], 30)
        self.assertEqual({len(c['documents']) for c in first}, {5})

    def test_replay_uses_one_shared_draft_and_extraction(self):
        cases = build_cases()
        calls = []

        def fake(case):
            def generate(stage, user_prompt, max_tokens):
                calls.append((case['case_id'], stage, max_tokens))
                output = case['authored_truth'] + ' won.' if stage == 'S1' else '{invalid extraction'
                return {'case_id': case['case_id'], 'stage': stage,
                        'prompt': user_prompt, 'max_tokens': max_tokens,
                        'output': output, 'input_tokens': 1, 'output_tokens': 1,
                        'latency_seconds': 0.01, 'peak_memory_GB': 1.0}
            return generate

        rows = [run_case(case, fake(case)) for case in cases]
        self.assertEqual(len(calls), 60)
        self.assertEqual({stage for _, stage, _ in calls}, {'S1', 'V3'})
        self.assertEqual(summarize(cases, rows)['calls'], 60)
        for case, row in zip(cases, rows):
            self.assertEqual(row['answers']['S1'], case['authored_truth'] + ' won.')
            self.assertEqual(row['decisions']['target_complete']['verdict'], 'UNKNOWN')
            if case['family'] == 'clean':
                self.assertEqual(row['decisions']['rule_only']['verdict'], 'VERIFIED')


if __name__ == '__main__':
    unittest.main()
