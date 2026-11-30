"""Non-inference tests for complete-context eligibility and matched scoring."""
import copy
import json
import math
import unittest

from experiments.exp056_full_abstract_nli import (
    CASES, DATA, SENTENCE_DATA, build_fixture, summarize, tokenizer,
)


class Exp056FullAbstractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(CASES.read_text())['cases']
        cls.sentences = json.loads(SENTENCE_DATA.read_text())
        cls.fixture = json.loads(DATA.read_text())
        cls.tok = tokenizer()

    def encode(self, premise, claim):
        return self.tok(premise, claim, truncation=False)['input_ids']

    def test_whole_abstract_selection_is_blind_to_gold_and_does_not_truncate(self):
        self.assertEqual(build_fixture(self.cases, self.sentences, self.encode), self.fixture)
        altered = [{**c, 'gold_label': 'arbitrary', 'gold_rationales': []} for c in self.cases]
        self.assertEqual(build_fixture(altered, self.sentences, self.encode), self.fixture)
        self.assertEqual(len(self.fixture['pairs']), 21)
        self.assertEqual(len(self.fixture['excluded_pairs']), 2)
        by_case = {c['case_id']: c for c in self.cases}
        for pair in self.fixture['pairs'] + self.fixture['excluded_pairs']:
            self.assertEqual(pair['premise'], ' '.join(
                by_case[pair['case_id']]['documents'][pair['source_id']]))
            self.assertEqual(pair['eligible'], pair['input_tokens'] <= 512)

    def test_matched_summary_keeps_exclusions_and_rejects_corrupt_scores(self):
        logits = [-2.0, 3.0, -1.0]
        terms = [math.exp(x-max(logits)) for x in logits]
        calls = [{**p, 'input_token_ids': self.encode(p['premise'], p['hypothesis']),
                  'truncated': False, 'logits': logits,
                  'probabilities': [x/sum(terms) for x in terms],
                  'nli_label': 'neutral', 'mapped_label': 'INSUFFICIENT',
                  'latency_seconds': .01} for p in self.fixture['pairs']]
        result = summarize(self.fixture, calls)
        self.assertEqual(result['new_nli_forward_passes'], 21)
        self.assertEqual(result['generator_calls'], 0)
        for arm in result['arms'].values():
            self.assertEqual(arm['matched_cases']+len(arm['exclusions']), 30)
            self.assertEqual(arm['retention']['abstract_gate']['correct_mistral_retained'], 0)
            self.assertEqual(arm['policies']['abstract_gate']['insufficient'], arm['matched_cases'])
        corrupted = copy.deepcopy(calls)
        corrupted[0]['probabilities'] = [.1, .8, .1]
        with self.assertRaises(ValueError):
            summarize(self.fixture, corrupted)
        corrupted = copy.deepcopy(calls)
        corrupted[0]['truncated'] = True
        with self.assertRaises(ValueError):
            summarize(self.fixture, corrupted)


if __name__ == '__main__':
    unittest.main()
