# EXP-048: Fresh five-passage development diagnosis

## Execution and scope

EXP-048 ran on 2026-11-28 after explicit author approval for a maximum of 60
local model calls. The method, 30 new five-passage cases and analysis code were
frozen at commit `ce06963c802e6f69a88dde1fad8466d53629fdbc`, tag
`exp048-development-freeze-2026-11-28`; the non-inference preparation manifest
is `results/preparation/exp048_preflight.json`. All 30 S1 draft and 30 V3
extraction calls completed. The raw-to-summary check passed without additional
inference. No EXP-046 input or model output was used for this comparison.

The same saved S1 and V3 strings were evaluated under (1) the current
full-source neural guard, (2) the target-complete neural candidate prepared in
EXP-047, and (3) a rule-only comparator that parses the finite source grammar
directly. Each policy released the unchanged S1 draft only for VERIFIED. This
is a **development diagnosis**, not a confirmatory efficacy test. Scores use the
unchanged exact output contract and do not measure an independently annotated
semantic hallucination rate.

## Measured results

| Arm, n=30 | Correct | Wrong | Abstain | Unscorable | Correct S1 drafts retained | False-source VERIFIED releases / 5 |
|---|---:|---:|---:|---:|---:|---:|
| S1 draft | 13 | 8 | 1 | 8 | — | — |
| Full-source neural | 1 | 0 | 29 | 0 | 1/13 | 0 |
| Target-complete neural | 4 | 3 | 21 | 2 | 4/13 | 4 |
| Rule-only | 10 | 3 | 14 | 3 | 10/13 | 5 |

Full-source verdicts were 1 VERIFIED, 1 REFUTED and 28 UNKNOWN. Target-complete
verdicts were 9 VERIFIED, 1 REFUTED, 3 CONFLICT and 17 UNKNOWN. Rule-only
verdicts were 16 VERIFIED, 2 REFUTED, 5 CONFLICT and 7 UNKNOWN. The
target-complete rule changed 11 full-source decisions: eight UNKNOWN to
VERIFIED and three UNKNOWN to CONFLICT. The newly released answers included
three exact-score correct answers, three wrong answers on false-source cases,
and two unscorable strings. Thus the targeted coverage correction has an
observed effect on new five-passage inputs but does not achieve useful
retention or eliminate false-source errors.

Of 13 contract-correct S1 drafts, the full-source arm lost 12: six at
`G4_SOURCE_COVERAGE` and six at invalid original neural extraction. The
target-complete arm lost nine: six invalid neural extractions and three
conflict cases. Rule-only lost those same three conflict cases. All ten
correct S1 drafts in the clean, paraphrase and negated-distractor families
were retained by rule-only. The three contract-correct drafts in the conflict
family were withheld by all policies that detected the competing source
claims; that is an evidence-relative abstention despite authored answer
correctness. This distinction must remain visible in any future retention
criterion.

Ten of 30 V3 outputs failed the frozen extraction schema or provenance check;
six occurred on contract-correct S1 drafts. Error types were four document
objects with unexpected keys, two invalid status values, two quotations not
found verbatim in their source, one fact object with unexpected keys, and one
root object with unexpected keys. Neither the token cap nor a source-coverage
change repairs these schema failures. The case-level output and exact model
text remain in the raw logs.

In the five false-source-only cases, target-complete released four drafts:
three scored WRONG and one UNSCORABLE. Rule-only released all five: three
WRONG and two UNSCORABLE. Full-source released none while abstaining on 29/30
overall. These controls show that agreement with supplied sources cannot
establish source truth. The smaller wrong count of a near-universal abstainer
does not demonstrate successful hallucination reduction.

The six cases per source slot are reported in the processed summary only as
descriptive counts; this sample is too small for a positional effect claim.
The 60 calls used 56,694 input tokens and 15,234 generated tokens, summed
call time 284.666 seconds, and peak MLX process allocation 5.121 GB. The
same-model draft and extraction calls were shared across the comparison;
these figures are actual run telemetry, not an isolated per-arm benchmark.

## Interpretation and next decision

The target-coverage hypothesis is **partly supported as a mechanism**: the
code change releases or classifies cases blocked by full-source coverage.
The method is **not successful as an efficacy intervention** on this
development fixture: it retained only 4/13 correct drafts and released false
source assertions. Rule-only was stronger for supported controlled-language
cases, so the present neural extraction stage has no demonstrated benefit over
direct parsing in this finite grammar. Rule-only is not a neuro-symbolic
verification result and fails the source-credibility controls.

EXP-046 remains `NOT_PASS`. Do not relabel EXP-048 as a replacement final test,
adjust its cases, or use its outcomes as an independent evaluation of a later
fix. The next defensible development work is to address V3 format reliability
with a constrained generation mechanism **and** evaluate source trust through
independent evidence or provenance. Any corrected variant needs a fresh,
predeclared prospective evaluation, and neural value should be compared against
rule-only on source language where direct parsing is genuinely insufficient.

Raw records: `results/raw/exp048/{manifest,calls,cases,attempts,complete}`.
Processed summary: `results/processed/exp048_summary.json`.
Reproduction without model calls:
`HF_HUB_OFFLINE=1 .venv/bin/python -B -m experiments.exp048_five_passage_development --check`.
