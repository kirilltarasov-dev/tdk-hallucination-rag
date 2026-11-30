# EXP-054: One-time held-out SciFact dev compact-output evaluation

**Status: preparation only; no inference or dev-label scoring has run.** The
candidate was selected from train-only development: ordinary greedy decoding
with the exact-enum prompt from EXP-053 and a deterministic symbolic validator
of the leading complete JSON object. The validator rejects duplicate or
extra fields, invalid labels and nonexistent citations; it discards trailing
commentary. It neither verifies semantic entailment nor source truth. Compare
it with the EXP-053 finite-choice decoder under the *same* prompt and model.
Native ordinary output is also scored to show the validator's contribution.

## Label-blind fixture and frozen controls

The 60 SciFact dev claim IDs were chosen by seed 54030 from claims having one
to five cited abstracts and at most 25 cited sentences. Selection used only
claim ID/text, citations and abstract lengths, **not evidence labels or
rationales**. The fixture omits gold annotations. The cited abstracts match
the pinned SciFact archive and manifest and do not overlap earlier
development fixtures' cited abstracts. The two calls per claim receive the
same ordered abstract sentences and explicit prompt. Alternate call order.

Use pinned `mlx-community/Mistral-7B-Instruct-v0.3-4bit` revision
`a4b8f870474b0eb527f466a03fbc187830d271f5`, greedy decoding and a
64-token output cap. Maximum **120 unique model calls and 7,680 generated
tokens**. Save full prompts, raw text/token IDs, finish reason, token counts,
time, peak MLX process memory, source hashes and call order. No retries,
repair prompts, replacement cases or automatic resume. A failure leaves the
run incomplete and all partial raw logs intact.

## Predeclared scoring

After calls, attach SciFact dev evidence annotations by claim ID. A claim
with no annotated evidence is INSUFFICIENT under the SciFact task contract; a
claim with exactly one evidence label is SUPPORT or CONTRADICT. Mixed-label
annotations, if any, remain in the sample but are excluded from label and
rationale agreement denominators and counted explicitly. A rationale is
eligible only when a SUPPORT/CONTRADICT claim has at least one single-sentence
gold rationale. Report total and by-label counts and denominators.

For native ordinary, validated-prefix ordinary and finite-choice outputs,
report JSON parseability, schema validity, literal citation validity, SciFact
label agreement, single-sentence rationale hit, invalid and INSUFFICIENT
predictions, by-label and paired transitions. Count a malformed or rejected
output as invalid, not as an incorrect label. The prefix validator may
canonicalize a complete leading object and discard trailing prose, but cannot
change any field value, select a different citation, or map label aliases.
Report the number of recovered native-invalid outputs. The adapted and native
ordinary policies share the **same model call**; there are only two calls per
claim. Report generated tokens, call time and peak MLX process memory by call
arm, without attributing speed gains to the offline adapter.

Primary descriptive outcomes are schema validity and label agreement for
validated-prefix ordinary versus finite-choice. Single-sentence rationale
hit is a secondary annotation-dependent outcome. Report paired discordance
counts. An exact two-sided McNemar/binomial p-value may be reported for
schema and label outcomes only if both policies have defined binary values
on the same cases; interpret with the small, selected sample. No threshold
or case selection may be changed after seeing dev outcomes. This is the only
planned use of SciFact dev for candidate selection/evaluation; further tuning
on dev is prohibited.

SciFact dev is public and may have been seen during model pretraining.
Dataset-provided citations are not a retriever, and agreement with SciFact
labels or rationales does not prove a human-validated hallucination-rate
reduction. Source credibility and the failed five-source EXP-046 criterion
remain separate unresolved questions. The author's rule requires explicit
approval before this 120-call inference run.
