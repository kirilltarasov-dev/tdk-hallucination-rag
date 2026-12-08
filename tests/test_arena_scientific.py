"""Scientific archive presentation checks, without inference dependencies."""
from collections import Counter
import copy
import json
from pathlib import Path
import tempfile
import unittest

from src.arena.scientific_replay import (
    ROOT, PINNED, OUTCOMES, build_case, export_scientific_case,
    gate_trace, load_scientific_archive,
)


class ScientificReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = load_scientific_archive()
        cls.cases = cls.archive['cases']

    def rebuild(self, case):
        return build_case(case['original_fixture'], case['original_generator_call'],
                          case['original_nli_call'], case['original_ledger_row'])

    def test_complete_population_and_all_outcomes(self):
        self.assertEqual(len({c['case_id'] for c in self.cases}), 204)
        self.assertEqual(Counter(c['outcome'] for c in self.cases), {
            'correct_retained': 20, 'correct_withheld': 36, 'wrong_withheld': 24,
            'wrong_retained': 1, 'baseline_abstention': 123})
        self.assertEqual(set(c['outcome'] for c in self.cases), set(OUTCOMES))
        for field, policy in [('baseline', 'baseline'), ('nli', 'nli'), ('final', 'gate')]:
            decisive = [c for c in self.cases if c[field] != 'INSUFFICIENT']
            p = self.archive['summary']['policies'][policy]
            self.assertEqual(sum(c[field] == c['gold_label'] for c in decisive), p['correct_decisive'])
            self.assertEqual(sum(c[field] != c['gold_label'] for c in decisive), p['wrong_decisive'])
            self.assertEqual(204-len(decisive), p['insufficient'])

    def test_false_release_and_lost_correct_answers_remain_visible(self):
        failed = next(c for c in self.cases if c['outcome'] == 'wrong_retained')
        self.assertEqual(failed['case_id'], 'E057-4531')
        self.assertEqual(failed['final'], 'CONTRADICT')
        self.assertEqual(failed['gold_label'], 'SUPPORT')
        lost = [c for c in self.cases if c['outcome'] == 'correct_withheld']
        self.assertEqual(sum(c['nli'] == 'INSUFFICIENT' for c in lost), 34)
        self.assertTrue(all(c['final'] == 'INSUFFICIENT' for c in lost))

    def test_gate_never_uses_gold_or_turns_neutral_into_contradiction(self):
        labels = ('SUPPORT', 'INSUFFICIENT', 'CONTRADICT')
        for baseline in labels:
            for nli in labels:
                trace = gate_trace(baseline, nli)
                expected = baseline if baseline == nli and baseline != 'INSUFFICIENT' else 'INSUFFICIENT'
                self.assertEqual(trace['label'], expected)
        # Changing only evaluation truth changes the outcome, never the gate trace.
        case = copy.deepcopy(next(c for c in self.cases if c['outcome'] == 'wrong_retained'))
        old_trace = case['gate_trace']
        case['original_fixture']['gold_label'] = 'CONTRADICT'
        case['original_ledger_row']['gold'] = 'CONTRADICT'
        rebuilt = self.rebuild(case)
        self.assertEqual(rebuilt['gate_trace'], old_trace)
        self.assertEqual(rebuilt['outcome'], 'correct_retained')

    def test_identity_and_ledger_mismatch_rejected(self):
        for field, key, value in [('original_nli_call', 'case_id', 'other'),
                                  ('original_ledger_row', 'gate', 'SUPPORT')]:
            case = copy.deepcopy(self.cases[0]); case[field][key] = value
            with self.assertRaises(ValueError):
                self.rebuild(case)

    def test_wrong_passage_and_citation_rejected(self):
        case = copy.deepcopy(self.cases[0])
        case['original_nli_call']['premise'] += ' changed'
        with self.assertRaisesRegex(ValueError, 'NLI input'):
            self.rebuild(case)
        case = copy.deepcopy(next(c for c in self.cases if c['baseline'] == 'SUPPORT'))
        raw = json.loads(case['original_generator_call']['output'])
        raw['source_id'] = 'invented-source'
        case['original_generator_call']['output'] = json.dumps(raw, sort_keys=True, separators=(',', ':'))
        with self.assertRaises(ValueError):
            self.rebuild(case)

    def test_bad_probabilities_argmax_and_nonfinite_scores_rejected(self):
        for key, value in [('probabilities', [1, 0, 0]), ('logits', [float('nan'), 0, 1]),
                           ('mapped_label', 'CONTRADICT')]:
            case = copy.deepcopy(self.cases[0]); case['original_nli_call'][key] = value
            with self.assertRaisesRegex(ValueError, 'NLI'):
                self.rebuild(case)

    def test_any_pinned_archive_corruption_blocks_loading(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in PINNED:
                path = root/name; path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT/name).read_bytes())
            for name in PINNED:
                original = (root/name).read_bytes()
                (root/name).write_bytes(original+b'\n')
                with self.assertRaisesRegex(ValueError, 'integrity check'):
                    load_scientific_archive(root)
                (root/name).write_bytes(original)

    def test_export_preserves_every_case_and_exact_raw_calls(self):
        for case in self.cases:
            exported = json.loads(export_scientific_case(case, self.archive['manifest']))
            self.assertEqual(exported['case'], case)
            self.assertEqual(exported['new_model_calls'], 0)
            self.assertEqual(exported['source_sha256'], PINNED)
            self.assertEqual(exported['mode'], 'recorded_replay')


if __name__ == '__main__':
    unittest.main()
