# EXP-052: Fresh SciFact compact-output development comparison

**Completed 2026-11-30.** The author explicitly approved at most 120 model
calls. The protocol, fixture, scoring code and dependency checks were frozen
at commit `541ea3bd6fc77b24441818467bc39cf0d283e788`, tag
`exp052-scifact-compact-freeze-2026-11-30`. The sealed preparation is
`results/preparation/exp052_preflight.json`. All 60 train claims received the
same prompt under both arms, with alternating call order. All 120 calls
completed with no retries or replacements. The raw-to-summary replay passed.

## Predeclared results

| Measure | Ordinary compact JSON | Finite-choice compact JSON |
|---|---:|---:|
| Calls | 60 | 60 |
| JSON parseable | 57 | 60 |
| Valid under the frozen compact schema | 0 | 60 |
| Exact predeclared JSON alternative | 0 | 60 |
| Label agreements with SciFact, valid outputs only | 0 | 33 |
| Single-sentence gold rationale hits, 40 eligible | 0 | 25 |
| INSUFFICIENT predictions, valid outputs only | 0 | 15 |
| Input tokens | 41,114 | 41,114 |
| Output tokens | 2,530 | 1,530 |
| Sum of call times | 65.70 s | 49.45 s |
| Peak MLX process allocation | 5.10 GB | 5.10 GB |

The ordinary arm's zero valid outputs means its predeclared label and
rationale counts are **unscorable**, not evidence that it made zero sound
judgments. The constrained arm agreed with the SciFact label in 15/20 SUPPORT,
7/20 CONTRADICT and 11/20 INSUFFICIENT cases. The 33/60 aggregate is a
balanced development-set result, not an estimate of deployment accuracy or
a hallucination rate. The token and time totals are descriptive measurements
of this run; they do not establish computational efficiency across workloads.

## Why the ordinary arm failed the schema

A separate **post hoc diagnostic** inspected the immutable raw outputs. Of
57 complete JSON objects, 29 used `SUPPORTS`, 13 used `CONTRADICTS`, and 15
used `INSUFFICIENT` with a non-null citation. All 57 had a literally valid
source ID and sentence index. Three other outputs stopped at the 64-token cap
and were incomplete JSON. These categories explain all 60 schema failures.
The shared prompt did not spell out the permitted label strings or the rule
that INSUFFICIENT requires null citation fields. Finite-choice decoding
imposed these rules directly; therefore this run confounds constrained
decoding with a missing prompt instruction for the ordinary arm.

For diagnosis only, mapping `SUPPORTS` to `SUPPORT` and `CONTRADICTS` to
`CONTRADICT` yields 32/60 ordinary-arm label agreements (13 SUPPORT,
7 CONTRADICT, 12 INSUFFICIENT), treating the three incomplete outputs as
wrong. The corresponding constrained count is 33/60. The mapped labels match
between arms on 56/57 complete ordinary outputs. Paired exploratory
correctness is 31 both right, 26 both wrong, two constrained-only right and
one ordinary-only right. The ordinary arm's cited sentence matches a
single-sentence gold rationale in 27/40 evidence cases, versus 25/40 for the
constrained arm. This alias mapping and rationale inspection were chosen
after seeing outputs; they **do not replace the frozen score or support a
confirmatory superiority claim**.

## Interpretation and next control

EXP-052 establishes reliable syntactic enforcement of this finite JSON
contract in a 60-case development sample. It does not show a material gain in
evidence-label agreement after accounting for the ordinary arm's predictable
label aliases. It also does not prove semantic entailment: a valid citation
only points to a sentence in a pinned abstract. SciFact supplied the cited
abstracts, so this is neither a realistic retriever test nor an end-to-end
RAG or hallucination-reduction evaluation. Source truth and the failed
five-source EXP-046 criterion remain unresolved.

The next justified control is a new, disjoint SciFact train study with an
identical prompt that explicitly lists the three exact labels and null-field
rule for **both** arms. It should retain the same two decoding modes and
predeclare format, label and rationale measures. Only after a stable candidate
is selected should SciFact dev be used once for a held-out evaluation. A
separate source-truth study is still required for claims about hallucinations.

Raw artifacts: `results/raw/exp052/`. Frozen primary summary:
`results/processed/exp052_summary.json`. Exploratory diagnostic:
`results/processed/exp052_posthoc_diagnostic.json`. Reproduction without
inference:

```sh
.venv/bin/python -m experiments.exp052_scifact_compact_comparison --check
.venv/bin/python -m experiments.exp052_posthoc_diagnostic --check
```
