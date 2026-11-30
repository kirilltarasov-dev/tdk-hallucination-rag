"""Non-inference controls for the independent NLI development fixture."""
import json
import unittest

from experiments.exp055_prepare_nli import CASES, DATA, ROWS, build_pairs
from experiments.exp055_independent_nli import LABEL_MAP, policy_for_arm, summarize


class Exp055PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(CASES.read_text())['cases']
        cls.rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
        cls.prepared = json.loads(DATA.read_text())

    def test_pairs_rebuild_without_gold_and_reuse_duplicate_citations(self):
        self.assertEqual(self.prepared, build_pairs(self.cases, self.rows))
        self.assertEqual(len(self.prepared['pairs']), 34)
        self.assertEqual(len(self.prepared['links']), 60)
        self.assertTrue(all('gold_label' not in pair for pair in self.prepared['pairs']))
        self.assertTrue(all(set(pair) == {'pair_id', 'case_id', 'source_id',
                                         'sentence_index', 'premise', 'hypothesis'}
                            for pair in self.prepared['pairs']))

    def test_disagreement_gate_abstains_without_changing_citation(self):
        links = {(link['case_id'], link['arm']): link
                 for link in self.prepared['links']}
        case = next(c for c in self.cases if any(
            link['case_id'] == c['case_id'] and link['arm'] == 'constrained_compact'
            and link['pair_id'] is not None for link in self.prepared['links']))
        row = next(r for r in self.rows if r['case_id'] == case['case_id'])
        baseline = row['evaluation']['constrained_compact']['label']
        opposite = 'CONTRADICT' if baseline == 'SUPPORT' else 'SUPPORT'
        pair_id = links[(case['case_id'], 'constrained_compact')]['pair_id']
        policy = policy_for_arm(case, row, 'constrained_compact',
                                {pair_id: {'mapped_label': opposite}}, links)
        self.assertEqual(policy['gate_label'], 'INSUFFICIENT')
        self.assertEqual(policy['reason'], 'nli_disagreement')

    def test_summary_replays_one_verdict_per_unique_pair(self):
        calls = [{**pair, 'nli_label': 'entailment',
                  'mapped_label': LABEL_MAP['entailment'],
                  'logits': [2.0, 0.0, -1.0],
                  'probabilities': [0.8437947344813395, 0.11419519938459449,
                                    0.04201006613406605],
                  'input_token_ids': [1, 2], 'input_tokens': 2,
                  'latency_seconds': .01}
                 for pair in self.prepared['pairs']]
        report = summarize(self.prepared, calls)
        self.assertEqual(report['unique_nli_pairs'], 34)
        self.assertEqual(report['generator_calls'], 0)
        self.assertEqual(report['arms']['constrained_compact']['n'], 30)
        calls[0]['hypothesis'] = 'tampered'
        with self.assertRaises(ValueError):
            summarize(self.prepared, calls)


if __name__ == '__main__':
    unittest.main()
