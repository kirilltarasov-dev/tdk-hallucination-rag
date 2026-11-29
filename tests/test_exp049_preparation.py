"""Non-inference checks for SciFact fixture isolation and paired call replay."""
import json
import unittest

from experiments.exp049_prepare_scifact import (
    DATA, MANIFEST, audit_cases, build_cases, build_manifest,
)
from experiments.exp049_scifact_compact_output import evaluate_output, run_case, summarize
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, canonical_choice


class Exp049PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = members(ARCHIVE.read_bytes())
        cls.corpus = records(files['data/corpus.jsonl'])
        cls.train = records(files['data/claims_train.jsonl'])
        cls.dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
                   for item in records(files['data/claims_dev.jsonl'])]
        cls.cases = json.loads(DATA.read_text())['cases']

    def test_fixture_and_registry_match_pinned_corpus(self):
        self.assertEqual(MANIFEST.read_bytes(), build_manifest(self.corpus))
        self.assertEqual(self.cases, build_cases(self.train, self.dev, self.corpus))
        self.assertEqual(audit_cases(self.cases, self.corpus, self.dev,
                                     MANIFEST.read_bytes())['dev_cited_doc_overlap'], 0)

    def test_paired_calls_and_raw_replay_use_same_prompt(self):
        calls = []

        def fake(arm, prompt, max_tokens, case):
            calls.append((case['case_id'], arm, prompt))
            output = canonical_choice('INSUFFICIENT')
            allowed = [[ord(character) for character in choice]
                       for choice in alternatives(case['claim'], case['documents'])]
            return {'case_id': case['case_id'], 'arm': arm, 'prompt': prompt,
                    'max_tokens': max_tokens, 'output': output,
                    'finish_reason': 'stop', 'generated_token_ids':
                        [ord(character) for character in output],
                    'allowed_token_sequences': allowed if arm == 'constrained_compact' else None,
                    'input_tokens': 1, 'output_tokens': 1,
                    'latency_seconds': .01, 'peak_memory_GB': 1.0}

        rows = [run_case(case, fake, bool(index % 2))
                for index, case in enumerate(self.cases)]
        self.assertEqual(len(calls), 120)
        for index in range(0, len(calls), 2):
            self.assertEqual(calls[index][2], calls[index+1][2])
        result = summarize(self.cases, rows)
        self.assertEqual(result['model_calls'], 120)
        self.assertEqual(result['arms']['constrained_compact']['constrained_sequence_complete'], 60)

    def test_truncated_constrained_choice_is_invalid_even_if_text_is_json(self):
        case = self.cases[0]
        output = canonical_choice('INSUFFICIENT')
        sequence = [ord(character) for character in output]
        call = {'arm': 'constrained_compact', 'output': output,
                'finish_reason': 'length', 'generated_token_ids': sequence,
                'allowed_token_sequences': [sequence]}
        result = evaluate_output(case, call)
        self.assertTrue(result['json_parseable'])
        self.assertFalse(result['schema_valid'])


if __name__ == '__main__':
    unittest.main()
