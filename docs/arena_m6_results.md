# Arena M6: recorded scientific evidence integration

Date: 2026-12-08. Software acceptance, not a new experiment.

The Scientific evidence mode now exposes all 204 completed EXP-057 HealthVer
pairs alongside the existing fictional Arena. It displays the verbatim claim
and supplied passage, Mistral and independent DeBERTa decisions, deterministic
agreement-rule explanation, benchmark annotation and original-call export.
Five outcome filters keep failures visible while full-population totals remain
fixed. No generation, retrieval, model download or live-ledger insertion occurs.

## Archived results preserved

| Outcome relative to benchmark labels | Pairs |
|---|---:|
| Correct decisive answer retained | 20 |
| Correct decisive answer withheld | 36 |
| Wrong decisive answer withheld | 24 |
| Wrong decisive answer retained | 1 |
| Baseline already abstained | 123 |

The archive retained 20/56 correct decisive answers and blocked 24/25 wrong
ones. The 35.7% correct retention remains below the frozen 80% criterion:
NOT_PASS. The UI preserves the three-policy comparison and paired utility
interval. These are previously measured results, not new findings. Benchmark
annotations are not independent human validation or source-credibility checks.

## Verification

- All 47 Arena unit tests passed, including eight new scientific archive tests.
- The updated portable CI command passed locally: 25 tests covering scoring,
  historical parsers, symbolic rules and the scientific archive. Eight tests
  overlap with the Arena suite; these totals must not be added as unique tests.
- Five SHA-256-pinned input files are read and parsed from the same bytes.
  All 204 identities, citations, NLI scores/argmax and gate ledger rows replay.
  Tests reject modified archive bytes, identity/ledger/citation mismatches,
  altered NLI inputs and nonfinite/inconsistent scores. Gold changes do not
  change the gate; exports preserve every original case and both saved calls.
- Final M6 browser acceptance passed all five filters, fixed totals, both
  correct-answer loss and wrong agreed release, case selection, exact download,
  return to EXP-044 and mobile layout without browser exceptions. Raw EXP-057
  files and existing local run/ledger storage were byte-unchanged.
- M1 browser regression passed; M2 navigation/isolation passed with actual
  inference explicitly disabled. No new model calls were made.
- Desktop overview, outcome screens and the 390-pixel mobile screenshot were
  inspected. An initial capture caught the sidebar transition over the mobile
  content; the final test waits until the collapsed sidebar leaves the viewport.
  Screenshots capture visible sections of Streamlit's scrolling container,
  not an entire printed page. No physical phone or venue network was tested.

Final acceptance evidence:
`results/demo/arena_m6_acceptance/283d00a9-f3af-46d7-8d0d-255420e00ce2/`.
Its `browser.json` includes hashes of the implementation, tests and contract;
`case_export.json` retains the original wrong-agreement example E057-4531.
PNG files show the overview, selected outcome views and mobile layout.
Earlier local browser attempts are preliminary and are not the final receipt.

## Limits and next step

This completes M6's read-only archive presentation contract. It does not close
live scientific-component integration, historical S3 replacement, retrieval,
source credibility, independent human review or audience validation. The label
agreement rule is not a genuine symbolic entailment proof, and DeBERTa has no
generated natural-language rationale. Softmax scores are shown as uncalibrated.
Portable display replay does not replace the original tokenizer-level replay.

EXP-057 remains the latest completed research experiment. Its candidate
validation cycle ended with NOT_PASS; neither SciFact dev nor HealthVer test
can be reused as fresh validation after adjustment. P0 stays 19 Done / 8 Partial /
1 Open; manuscript v13 and all experimental artifacts remain unchanged.
The next bounded demonstration step is a reproducible presentation walkthrough;
live scientific integration would need its own input contract and separately
approved model-call acceptance, without claiming new efficacy evidence.
