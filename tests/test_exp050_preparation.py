"""Non-inference controls for the fresh EXP-050 SciFact fixture and replay."""
import json
import unittest

from experiments.exp050_prepare_scifact import DATA, OLD, audit, build_cases
from experiments.exp050_scifact_chunked_prefill import run_case, summarize
from experiments.exp049_prepare_scifact import MANIFEST
from experiments.scifact_dataset import ARCHIVE, members, records
from src.verification.compact_evidence_choice import alternatives, canonical_choice


class Exp050PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = members(ARCHIVE.read_bytes())
        cls.corpus = records(files['data/corpus.jsonl'])
        cls.train = records(files['data/claims_train.jsonl'])
        cls.dev = [{k: item[k] for k in ('id', 'claim', 'cited_doc_ids')}
                   for item in records(files['data/claims_dev.jsonl'])]
        cls.old = json.loads(OLD.read_text())['cases']
        cls.cases = json.loads(DATA.read_text())['cases']

    def test_fresh_cases_are_deterministic_and_disjoint(self):
        self.assertEqual(self.cases,
                         build_cases(self.train, self.dev, self.corpus, self.old))
        report = audit(self.cases, self.dev, self.corpus, self.old,
                       MANIFEST.read_bytes())
        self.assertEqual((report['exp049_claim_overlap'],
                          report['exp049_abstract_overlap'],
                          report['dev_cited_doc_overlap']), (0, 0, 0))

    def test_paired_replay_uses_unchanged_compact_score_contract(self):
        output = canonical_choice('INSUFFICIENT')

        def fake(arm, prompt, max_tokens, case):
            sequence = [ord(ch) for ch in output]
            options = [[ord(ch) for ch in choice]
                       for choice in alternatives(case['claim'], case['documents'])]
            return {'case_id': case['case_id'], 'arm': arm, 'prompt': prompt,
                    'max_tokens': max_tokens, 'output': output,
                    'finish_reason': 'stop', 'generated_token_ids': sequence,
                    'allowed_token_sequences': options if arm == 'constrained_compact' else None,
                    'input_tokens': 1, 'output_tokens': 1,
                    'latency_seconds': .01, 'peak_memory_GB': 1.0}

        rows = [run_case(case, fake, bool(index % 2))
                for index, case in enumerate(self.cases)]
        result = summarize(self.cases, rows)
        self.assertEqual(result['experiment_id'], 'EXP-050')
        self.assertEqual(result['model_calls'], 120)
        self.assertEqual(result['arms']['constrained_compact']['constrained_sequence_complete'], 60)


if __name__ == '__main__':
    unittest.main()
