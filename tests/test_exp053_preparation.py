"""Non-inference checks for EXP-053's fresh fixture and prompt control."""
import json
import unittest

from experiments.exp049_prepare_scifact import MANIFEST
from experiments.exp053_prepare_scifact import DATA, PRIOR, SMOKE, audit, build_cases
from experiments.exp053_explicit_prompt_control import explicit_prompt, run_case, summarize
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, canonical_choice


class Exp053PreparationTests(unittest.TestCase):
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

    def test_selection_rebuilds_with_no_prior_or_dev_overlap(self):
        self.assertEqual(self.cases, build_cases(
            self.train, self.dev, self.corpus, self.prior, self.smoke))
        report = audit(self.cases, self.dev, self.corpus,
                       self.prior, self.smoke, MANIFEST.read_bytes())
        self.assertEqual(report['n'], 30)
        self.assertEqual(report['labels'], {
            'SUPPORT': 10, 'CONTRADICT': 10, 'INSUFFICIENT': 10})
        self.assertEqual(report['prior_claim_overlap'], 0)
        self.assertEqual(report['prior_abstract_overlap'], 0)
        self.assertEqual(report['dev_cited_doc_overlap'], 0)

    def test_same_explicit_prompt_and_replay(self):
        case = self.cases[0]
        prompt = explicit_prompt(case['claim'], case['documents'])
        self.assertIn('SUPPORT, CONTRADICT, or INSUFFICIENT', prompt)
        self.assertIn('set source_id and sentence_index to null', prompt)
        self.assertNotIn('gold_label', prompt)
        output = canonical_choice('INSUFFICIENT')

        def fake(arm, supplied_prompt, max_tokens, item):
            self.assertEqual(supplied_prompt,
                             explicit_prompt(item['claim'], item['documents']))
            sequence = [ord(character) for character in output]
            options = [[ord(character) for character in choice]
                       for choice in alternatives(item['claim'], item['documents'])]
            return {'case_id': item['case_id'], 'arm': arm,
                    'prompt': supplied_prompt, 'max_tokens': max_tokens,
                    'output': output, 'finish_reason': 'stop',
                    'generated_token_ids': sequence,
                    'allowed_token_sequences': options if arm == 'constrained_compact' else None,
                    'input_tokens': 1, 'output_tokens': len(sequence)+1,
                    'latency_seconds': .01, 'peak_memory_GB': 1.0}

        rows = [run_case(item, fake, bool(index % 2))
                for index, item in enumerate(self.cases)]
        report = summarize(self.cases, rows)
        self.assertEqual(report['model_calls'], 60)
        self.assertEqual(report['arms']['free_compact']['schema_valid'], 30)
        self.assertEqual(report['arms']['constrained_compact']['schema_valid'], 30)
        self.assertEqual(report['arms']['free_compact']['correct_labels'], 10)
        rows[0]['calls']['free_compact']['prompt'] = 'tampered'
        with self.assertRaises(ValueError):
            summarize(self.cases, rows)


if __name__ == '__main__':
    unittest.main()
