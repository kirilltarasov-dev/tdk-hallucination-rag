# EXP-053: Exact-enum prompt control on fresh SciFact train claims

**Completed 2026-11-30** after the author approved the prepared 60-call
control. Code, prompt, fixture and protocol were frozen at commit
`72755b5928bf29d1afaf2bbb551f8d661a019e84`, tag
`exp053-explicit-prompt-freeze-2026-11-30`. All 30 claims received two calls
with the same exact-enum prompt and alternating arm order. All 60 calls
completed without retries or replacements. Raw-to-summary replay passed.

| Predeclared measure | Ordinary decoding | Finite-choice decoding |
|---|---:|---:|
| Calls | 30 | 30 |
| JSON parseable and schema valid | 29 | 30 |
| Exact authored JSON alternative | 0 | 30 |
| SciFact label agreement | 18/30 | 18/30 |
| Single-sentence gold rationale hits | 14/20 | 7/20 |
| INSUFFICIENT predictions among valid outputs | 7 | 8 |
| Input tokens | 23,407 | 23,407 |
| Output tokens | 1,088 | 764 |
| Sum of call times | 31.10 s | 25.74 s |
| Peak MLX process allocation | 5.10 GB | 5.10 GB |

The only invalid ordinary output was a valid JSON object followed by an
explanation, cut off at the 64-token limit. With the exact allowed labels and
null-citation rule in the shared prompt, ordinary schema validity rose from
0/60 in EXP-052 to 29/30 on this separate fixture. This supports the
diagnosis that EXP-052's ordinary-arm failure was largely a prompt-contract
problem. These are different claim sets, so the across-experiment change is
descriptive rather than a paired effect estimate.

Both arms agreed with the SciFact label in the same 18 cases overall (9/10
SUPPORT, 3/10 CONTRADICT, 6/10 INSUFFICIENT for each arm). Paired label
outcomes were 17 both right, 10 both wrong, one ordinary-only right, one
constrained-only right, and one invalid ordinary output with a wrong
constrained label. The two arms assigned the same label on 27 of the 29
parseable ordinary outputs. **No label-agreement advantage was observed for
finite-choice decoding.**

The rationale result is an adverse finding for finite-choice decoding in
this small sample: it selected a single-sentence gold rationale in 7/20
evidence cases, versus 14/20 ordinary. Paired hits were seven both right,
seven ordinary-only right, five both wrong, and one invalid ordinary output
with a constrained miss. In the seven ordinary-only hits, both arms chose the
same cited abstract but different sentence indices. This suggests a
candidate-selection effect in finite-choice decoding; prefix probability
bias is a hypothesis, not an established cause. A post-run diagnostic also
found the joint correct-label-and-rationale count was 8/20 ordinary versus
4/20 finite-choice. It was not a predeclared primary measure.

An inspection of the seven disagreements is recorded in
`docs/exp053_rationale_diagnostic.md`. Some constrained sentences supply
related context or partial evidence, and SciFact's selected rationale
sentences may not exhaust all acceptable evidence. Therefore the 7/20 versus
14/20 difference is a **gold-annotation match**, not a human-validated
semantic error rate. Several ordinary gold-rationale hits also had the wrong
label.

The format benefit is therefore narrow: a hard constraint guaranteed the
authored JSON form on this sample, while a clear prompt achieved 29/30 and
the constraint did not improve semantic label agreement. The smaller token
and call-time totals are descriptive for this run and do not demonstrate
general computational efficiency. SciFact's supplied citations are not a
retriever, matching a gold rationale is not independently verified source
truth, and neither arm establishes an end-to-end hallucination-rate gain.
EXP-046 remains NOT_PASS.

The immediate follow-up was an **offline analysis of the seven paired
rationale disagreements** against their pinned abstracts and gold rationale
annotations. Any correction must then be predeclared and tested on fresh
data. A held-out SciFact dev evaluation should not be launched from this
result alone.

That non-inference review is now in `docs/exp053_rationale_diagnostic.md`.
A separate **post hoc offline simulation** of a symbolic leading-JSON
validator recovered the one ordinary output with a complete JSON object
followed by explanation. On the already-seen 30 cases, the adapted ordinary
outputs were 30/30 structurally valid, with unchanged 18/30 label agreements
and 14/20 gold rationale hits. This is not a prospective result or a
semantic verifier. The adapter rejects malformed objects, duplicate fields,
invalid labels and nonexistent citations; it discards trailing commentary.
Implementation: `src/verification/validated_json_prefix.py`; raw replay:
`experiments/exp053_prefix_posthoc.py`; descriptive output:
`results/processed/exp053_prefix_posthoc.json`. A fresh, frozen prospective
comparison is required before treating this adapter as an evaluated method.

Raw records: `results/raw/exp053/`. Processed summary:
`results/processed/exp053_summary.json`. Non-inference replay:

```sh
.venv/bin/python -m experiments.exp053_explicit_prompt_control --check
```
