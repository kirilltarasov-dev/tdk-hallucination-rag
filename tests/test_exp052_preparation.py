"""Non-inference controls for the frozen EXP-052 development comparison."""
import json
import unittest

from experiments.exp049_prepare_scifact import MANIFEST
from experiments.exp052_prepare_scifact import DATA, PRIOR, SMOKE, audit, build_cases
from experiments.exp052_scifact_compact_comparison import run_case, summarize
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, canonical_choice


class Exp052PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = members(ARCHIVE.read_bytes())
        cls.corpus = records(files['data/corpus.jsonl'])
        cls.train = records(files['data/claims_train.jsonl'])
        cls.dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
                   for item in records(files['data/claims_dev.jsonl'])]
        cls.prior = [case for path in PRIOR
                     for case in json.loads(path.read_text())['cases']]
        cls.smoke = json.loads(SMOKE.read_text())
        cls.cases = json.loads(DATA.read_text())['cases']

    def test_selection_rebuilds_and_excludes_prior_and_dev(self):
        self.assertEqual(self.cases, build_cases(
            self.train, self.dev, self.corpus, self.prior, self.smoke))
        report = audit(self.cases, self.dev, self.corpus,
                       self.prior, self.smoke, MANIFEST.read_bytes())
        self.assertEqual(len(self.cases), 60)
        self.assertEqual(report['prior_claim_overlap'], 0)
        self.assertEqual(report['prior_abstract_overlap'], 0)
        self.assertEqual(report['dev_cited_doc_overlap'], 0)

    def test_paired_replay_preserves_invalid_and_label_counts(self):
        output = canonical_choice('INSUFFICIENT')

        def fake(arm, prompt, max_tokens, case):
            sequence = [ord(character) for character in output]
            options = [[ord(character) for character in choice]
                       for choice in alternatives(case['claim'], case['documents'])]
            return {'case_id': case['case_id'], 'arm': arm, 'prompt': prompt,
                    'max_tokens': max_tokens, 'output': output,
                    'finish_reason': 'stop', 'generated_token_ids': sequence,
                    'allowed_token_sequences': options if arm == 'constrained_compact' else None,
                    'input_tokens': 1, 'output_tokens': len(sequence) + 1,
                    'latency_seconds': .01, 'peak_memory_GB': 1.0}

        rows = [run_case(case, fake, bool(index % 2))
                for index, case in enumerate(self.cases)]
        result = summarize(self.cases, rows)
        self.assertEqual(result['experiment_id'], 'EXP-052')
        self.assertEqual(result['model_calls'], 120)
        self.assertEqual(result['arms']['constrained_compact']['schema_valid'], 60)
        self.assertEqual(result['arms']['free_compact']['correct_labels'], 20)
        self.assertEqual(result['arms']['constrained_compact']['correct_labels'], 20)
        self.assertEqual(result['paired_prediction_transitions'], [
            {'free': 'INSUFFICIENT', 'constrained': 'INSUFFICIENT', 'n': 60}])
        rows[0]['calls']['constrained_compact']['output'] = 'truncated'
        with self.assertRaises(ValueError):
            summarize(self.cases, rows)


if __name__ == '__main__':
    unittest.main()
