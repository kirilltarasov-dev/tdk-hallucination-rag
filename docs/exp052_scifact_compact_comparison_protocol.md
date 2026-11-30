# EXP-052: Fresh SciFact compact-output development comparison

**Status: preparation only; inference not authorized or run.** EXP-049 and
EXP-050 are preserved incomplete integration runs. EXP-051 passed a single
technical constrained-generation smoke but did not measure model quality.
EXP-052 is the first planned multi-case comparison after that gate.

## Objective and controlled comparison

Measure whether closed-choice JSON decoding improves output validity on
natural scientific abstracts without degrading SciFact label agreement or
single-sentence rationale selection. Use pinned
`mlx-community/Mistral-7B-Instruct-v0.3-4bit` revision
`a4b8f870474b0eb527f466a03fbc187830d271f5`, greedy decoding. Every case
receives two independent calls with the **same** claim, ordered cited abstract
sentences and prompt: `free_compact` ordinary decoding and
`constrained_compact` finite-choice decoding. Alternate call order by case
index. Both have a 64-token output cap. The constrained decoder permits only
one predeclared JSON alternative, then EOS; text, token sequence and citation
are checked independently. The model never sees gold labels or rationale
indices.

## Fresh data and budget

Use 60 deterministic SciFact train claims, seed 52030, with 20 SUPPORT,
20 CONTRADICT and 20 with no annotated evidence (INSUFFICIENT under this
dataset contract). Claim IDs, normalized claim strings and cited abstract IDs
are disjoint from EXP-049, EXP-050, EXP-051 and SciFact dev. Dev evidence
labels remain uninspected. Each case supplies one to five cited abstracts and
at most 25 sentences; SUPPORT/CONTRADICT cases have at least one
single-sentence gold rationale. Every abstract matches the pinned SciFact
archive and full-corpus source manifest. Dataset-provided citations are not
a real retriever; document hashes show identity, not truth.

Maximum **120 unique calls and 7,680 generated tokens**. The dummy-model MLX
streaming check and EXP-051 technical PASS are preflight gates. Save prompt,
chat text, generated token IDs and text, EOS reason, call order, exact input
and output token counts, time and peak MLX process memory. No retries, repair
prompts, replacement cases, automatic resumption or expanding the sample
after seeing outcomes. A failure leaves the raw attempt/call/case log and is
reported as incomplete.

## Measures and limits

For each arm report strict JSON parseability, exact-choice and schema validity,
SciFact-label agreement among all 60 cases, gold single-sentence rationale
hits among the 40 SUPPORT/CONTRADICT cases, predictions of INSUFFICIENT,
invalid outputs, by-label and paired case transitions, tokens, latency and
peak process memory. Keep malformed or truncated outputs invalid, rather than
coercing them to wrong labels or refusals. A citation index can be checked
literally against a pinned abstract; this does not prove semantic entailment.
No statistical success threshold is retrofitted to this train-only development
comparison.

If the constrained arm is useful, freeze a candidate and predeclare a separate
evaluation on the held-out SciFact dev split. Public dev data and possible
pretraining contamination limit claims. EXP-052 cannot establish factual
source credibility, end-to-end RAG gains or a human-validated hallucination
rate. The author's research rule requires explicit approval before this
120-call inference run; preparation is not approval.
