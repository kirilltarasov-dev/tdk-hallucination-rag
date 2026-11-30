"""Decision and leakage controls for the prospective external evaluation."""
import copy
import json
import math
import unittest

from experiments.exp057_healthver_transfer import (
    DATA, analysis, gate, premise, prompt, replay, select_rows, tokenizers,
)
from src.verification.compact_evidence_choice import prepare_closed_choice


class HealthVerTransferTests(unittest.TestCase):
    def test_selection_ignores_labels_and_rejects_duplicate_content(self):
        rows = [{'id': str(i), 'claim': c, 'evidence': e, 'label': 'Support'}
                for i, (c, e) in enumerate([('A', 'X'), ('a ', 'Y'),
                    ('B', 'x'), ('C', 'Z'), ('prior', 'new')])]
        selected, skipped = select_rows(rows, {'prior'}, set())
        altered = copy.deepcopy(rows)
        for row in altered:
            row['label'] = 'arbitrary'
        again, skipped_again = select_rows(altered, {'prior'}, set())
        self.assertEqual([r['id'] for r in selected], [r['id'] for r in again])
        self.assertEqual(skipped, skipped_again)
        self.assertEqual(len({r['claim'].strip().lower() for r in selected}), len(selected))
        self.assertEqual(len({r['evidence'].strip().lower() for r in selected}), len(selected))
        self.assertTrue(any(s['reason'] == 'prior_claim_overlap' for s in skipped))

    def test_gate_never_resurrects_abstention_or_changes_decisive_polarity(self):
        labels = ['SUPPORT', 'CONTRADICT', 'INSUFFICIENT', None]
        for baseline in labels:
            for nli in labels:
                result = gate(baseline, nli)
                self.assertIn(result, [baseline, 'INSUFFICIENT'])
                if result != 'INSUFFICIENT':
                    self.assertEqual(baseline, nli)
        self.assertEqual(gate('SUPPORT', None), 'INSUFFICIENT')

    def ledger(self, keep):
        rows = []
        for cluster in range(12):
            for i in range(10):
                rows.append({'cluster': str(cluster), 'gold': 'SUPPORT',
                    'baseline': 'SUPPORT', 'gate': 'SUPPORT' if i < keep else 'INSUFFICIENT',
                    'nli': 'SUPPORT' if i < keep else 'INSUFFICIENT'})
            for _ in range(4):
                rows.append({'cluster': str(cluster), 'gold': 'INSUFFICIENT',
                    'baseline': 'SUPPORT', 'gate': 'INSUFFICIENT', 'nli': 'INSUFFICIENT'})
        return rows

    def test_retention_cannot_be_hidden_by_improved_accuracy_or_utility(self):
        result = analysis(self.ledger(7))
        self.assertEqual(result['screen'], 'NOT_PASS')
        self.assertGreater(result['paired_utility_difference'], 0)
        self.assertAlmostEqual(result['correct_decisive_retention'], .7)
        self.assertEqual(analysis(self.ledger(8))['screen'], 'PASS')
        self.assertEqual(analysis(self.ledger(8), invalid=1)['screen'], 'INCONCLUSIVE')

    def test_abstain_on_everything_fails_and_zero_correct_is_inconclusive(self):
        self.assertEqual(analysis(self.ledger(0))['screen'], 'NOT_PASS')
        rows = [r for r in self.ledger(0) if r['gold'] == 'INSUFFICIENT']
        self.assertEqual(analysis(rows)['screen'], 'INCONCLUSIVE')

    def test_raw_replay_and_corruption_rejection_without_model_inference(self):
        cases = json.loads(DATA.read_text())['cases'][:3]
        gen_tok, nli_tok = tokenizers()
        gen, nli, lengths = [], [], {}
        for case in cases:
            chat = gen_tok.apply_chat_template([{'role': 'user', 'content': prompt(case)}],
                                               tokenize=False, add_generation_prompt=True)
            ids = gen_tok.encode(chat, add_special_tokens=not chat.startswith(gen_tok.bos_token))
            choices = prepare_closed_choice(case['claim'], case['documents'],
                lambda s: gen_tok.encode(s, add_special_tokens=False))
            gen.append({'case_id': case['case_id'], 'prompt': prompt(case), 'chat_prompt': chat,
                'input_token_ids': ids, 'input_tokens': len(ids), 'output_tokens': len(choices['sequences'][1]),
                'max_tokens': 64, 'output': choices['choices'][1],
                'generated_token_ids': list(choices['sequences'][1]), 'peak_memory_GB': 0,
                'latency_seconds': 0})
            tokens = nli_tok(premise(case), case['claim'], truncation=False)['input_ids']
            lengths[case['case_id']] = len(tokens)
            if len(tokens) <= 512:
                logits = [1., 0., -1.]
                terms = [math.exp(v-1.) for v in logits]
                nli.append({'case_id': case['case_id'], 'premise': premise(case),
                    'hypothesis': case['claim'], 'input_token_ids': tokens, 'input_tokens': len(tokens),
                    'truncated': False, 'logits': logits, 'probabilities': [v/sum(terms) for v in terms],
                    'mapped_label': 'SUPPORT', 'latency_seconds': 0})
        report = {'nli_pair_lengths': lengths,
                  'overlength_nli_cases': [k for k, v in lengths.items() if v > 512]}
        result = replay(cases, gen, nli, report)
        self.assertEqual(result['n'], 3)
        self.assertEqual(result['invalid_generator_outputs'], 0)
        self.assertTrue(nli)
        damaged = copy.deepcopy(nli)
        damaged[0]['probabilities'][0] = float('nan')
        with self.assertRaises(ValueError):
            replay(cases, gen, damaged, report)
        damaged = copy.deepcopy(gen)
        damaged[0]['prompt'] = 'different input'
        with self.assertRaises(ValueError):
            replay(cases, damaged, nli, report)


if __name__ == '__main__':
    unittest.main()
