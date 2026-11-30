# EXP-054: One-time held-out SciFact dev evaluation

**Completed 2026-11-30** after explicit author approval for a maximum of
120 model calls. The label-blind fixture, protocol and code were frozen at
commit `f581f33aa4b1244211b9d9bb1b083c72303ba0ff`, tag
`exp054-scifact-dev-freeze-2026-11-30`. Sixty dev claims were chosen without
using evidence labels or rationales; the selected fixture contains neither.
The pinned Mistral model received the same exact-enum prompt in two decoding
arms, with alternating order. All 120 calls completed with no retry or case
replacement. The raw-to-summary replay passed. All 60 selected claims had a
single scorable SciFact label; 35 had at least one single-sentence annotated
evidence rationale.

## Predeclared results

Native ordinary and validated-prefix ordinary are two analyses of the
**same 60 ordinary calls**. There were only 120 total model calls.

| Measure | Native ordinary | Validated-prefix ordinary | Finite-choice |
|---|---:|---:|---:|
| Schema-valid output | 59/60 | 60/60 | 60/60 |
| SciFact label agreement | 40/60 | 41/60 | 42/60 |
| Gold single-sentence rationale hit | 25/35 | 25/35 | 24/35 |
| SUPPORT agreement | 19/22 | 19/22 | 21/22 |
| CONTRADICT agreement | 2/14 | 2/14 | 2/14 |
| INSUFFICIENT agreement | 19/24 | 20/24 | 19/24 |

The symbolic prefix validator recovered the sole native-invalid ordinary
response. That response started with a complete, schema-valid INSUFFICIENT
JSON object, then added prose that reached the 64-token limit. The validator
kept the leading object and discarded the explanation. It did not change any
label or citation value, and it made no extra model call. Thus both evaluated
policies produced 60/60 structurally valid outputs on this held-out sample,
without evidence that either selected more correct labels or rationales.

The paired comparison of validated-prefix ordinary versus finite-choice had
40 claims correct in both, 17 incorrect in both, one correct only with the
validator and two correct only with finite-choice. The exact two-sided paired
discordance test is p = 1.0. For the 35 rationale-eligible claims, 21 hit the
gold sentence in both, seven missed in both, four hit only with the validator
and three only with finite-choice (exploratory paired p = 1.0). Schema
validity was 60/60 in both, so it has no discordant pair. These small
discordance counts support **no superiority conclusion**; p = 1.0 is not
evidence that the methods are equivalent.

The call arms each used 43,738 input tokens. Ordinary generated 2,033 output
tokens across 60 calls; finite-choice generated 1,489. Sum of call times was
58.05 s versus 49.40 s; both reported 5.10 GB peak MLX process allocation.
These are descriptive run measurements, not a general computational
efficiency result. The offline prefix validator has no separate model-token
or inference-time budget.

## Common failure on contradictions

The larger result is shared: both evaluated policies agreed with only 2/14
SciFact CONTRADICT labels. They made the **same prediction on all 14** of
these claims: eight SUPPORT, four INSUFFICIENT and two CONTRADICT. Cases
include explicit negation (for example, “LDL cholesterol has no involvement
in the development of cardiovascular disease”) and opposite-direction
relations. This is a post-run error description, not a test of a new polarity
intervention. The model's citations and labels must not be treated as
independently verified entailment.

## Scientific scope

This is the planned one-time use of SciFact dev for this candidate. The dev
labels must not be used to tune and re-evaluate another candidate on the same
split. Public SciFact content may have appeared in model pretraining. The
experiment used dataset-provided cited abstracts rather than a live
retriever. Schema validity, SciFact agreement and annotation matches are
distinct from source truth or a human-validated hallucination rate.
EXP-046's five-source criterion remains NOT_PASS; this evaluation does not
reverse it or prove the thesis title's broad reduction claim.

The next investigation should return to train-only development or an
independent dataset to diagnose contradiction and polarity errors, while
preserving this dev result as held-out evidence. A source-credibility test is
also needed before claiming end-to-end hallucination reduction.

Raw artifacts: `results/raw/exp054/`. Processed summary:
`results/processed/exp054_summary.json`. Reproduction without model calls:

```sh
.venv/bin/python -m experiments.exp054_scifact_dev_heldout --check
```
