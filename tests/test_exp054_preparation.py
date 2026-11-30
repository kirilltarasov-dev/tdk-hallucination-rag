"""Label-blind held-out selection and non-inference replay controls."""
import json
import unittest

from experiments.exp049_prepare_scifact import MANIFEST
from experiments.exp054_prepare_scifact_dev import DATA, audit, build_cases
from experiments.exp054_scifact_dev_heldout import run_case, summarize
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, canonical_choice


class Exp054PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = members(ARCHIVE.read_bytes())
        cls.corpus = records(files['data/corpus.jsonl'])
        cls.dev_projection = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
                              for item in records(files['data/claims_dev.jsonl'])]
        cls.cases = json.loads(DATA.read_text())['cases']

    def test_selection_is_deterministic_and_annotation_blind(self):
        self.assertEqual(self.cases, build_cases(self.dev_projection, self.corpus))
        report = audit(self.cases, self.dev_projection, self.corpus,
                       MANIFEST.read_bytes())
        self.assertEqual(report['n'], 60)
        self.assertFalse(report['selection_uses_gold_annotations'])
        self.assertTrue(all('gold_label' not in case and 'evidence' not in case
                            for case in self.cases))
        with self.assertRaises(ValueError):
            build_cases([{**self.dev_projection[0], 'evidence': {}}], self.corpus)

    def test_prefix_policy_shares_one_free_call_and_replays(self):
        case = {**self.cases[0], 'gold_label': 'INSUFFICIENT',
                'gold_rationales': [], 'single_sentence_gold_eligible': False,
                'gold_status': 'scorable'}
        canonical = canonical_choice('INSUFFICIENT')

        def fake(arm, prompt, max_tokens, item):
            options = [[ord(ch) for ch in choice]
                       for choice in alternatives(item['claim'], item['documents'])]
            output = canonical + '\nExtra explanation.' if arm == 'free_compact' else canonical
            return {'case_id': item['case_id'], 'arm': arm, 'prompt': prompt,
                    'max_tokens': max_tokens, 'output': output,
                    'finish_reason': 'stop',
                    'generated_token_ids': [ord(ch) for ch in canonical],
                    'allowed_token_sequences': options if arm == 'constrained_compact' else None,
                    'input_tokens': 1, 'output_tokens': 2,
                    'latency_seconds': .01, 'peak_memory_GB': 1.0}

        row = run_case(case, fake)
        result = summarize([case], [row])
        self.assertEqual(result['model_calls'], 2)
        self.assertEqual(result['policies']['free_native']['schema_valid'], 0)
        self.assertEqual(result['policies']['free_validated_prefix']['schema_valid'], 1)
        self.assertEqual(result['policies']['constrained']['schema_valid'], 1)
        self.assertEqual(result['free_native_invalid_recovered_by_prefix'], 1)
        row['adapted_free']['output'] = 'tampered'
        with self.assertRaises(ValueError):
            summarize([case], [row])


if __name__ == '__main__':
    unittest.main()
