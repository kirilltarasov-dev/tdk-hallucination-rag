# EXP-050: Fresh SciFact compact-output development run after MLX integration fix

**Status: preparation only; no inference authorized or run.** EXP-049 is an
incomplete technical run, not a result: it saved one ordinary call, then
failed before the constrained decoder emitted a token. Preserve its raw log
and failure record. EXP-050 uses a distinct ID and fresh SciFact train claims
and abstracts. It does not overwrite or resume EXP-049.

## Purpose and single implementation correction

The installed MLX-LM pre-fills the prompt in chunks. Its logits processor
receives the remaining prompt tail on the first call, then that tail plus
generated tokens on later calls. The frozen EXP-049 processor assumed it would
receive the entire prompt history and raised an error. The corrected
development processor records the first observed prompt tail and counts only
subsequently appended tokens. A unit test simulates chunked prefill; the
first live constrained call remains a technical integration check. This
correction does not change the compact JSON options, tokenizer, model,
prompts, SciFact label scorer or provenance assumptions.

## Fresh fixture and matched comparison

Use the same pinned official SciFact archive and all-abstract hash registry as
EXP-049. Select 60 different train claims with seed 50029: 20 SUPPORT,
20 CONTRADICT and 20 with no annotated evidence (INSUFFICIENT under this
dataset contract). Claim IDs, normalized claim text and all cited abstract IDs
are disjoint from EXP-049's fixture. Selected cited abstract IDs are also
disjoint from SciFact dev cited abstract IDs. Dev evidence labels remain
uninspected. Each case has one to five cited abstracts, no more than 25 total
sentences, and positive/contradictory cases have at least one one-sentence
annotated rationale. The provided citations are not a real retriever.

Make two independent calls with the same prompt on every case, alternating
order by case index: `free_compact` ordinary greedy generation and
`constrained_compact` greedy generation with the finite JSON choice mask.
Both use cached `mlx-community/Mistral-7B-Instruct-v0.3-4bit` revision
`a4b8f870474b0eb527f466a03fbc187830d271f5`, 64 output tokens maximum.
The constrained run allows EOS only after a complete predeclared JSON text;
the saved output must also pass an exact text and token-sequence check.

At most 120 calls and 7,680 generated tokens. No retry, prompt repair,
replacement case or restart after inspecting outputs. If the first or any
later call fails, keep all partial raw records and report the run incomplete.
The corrected integration code is frozen before inference.

Report JSON parseability, strict schema validity, exact-choice validity,
SciFact-label agreement, gold one-sentence rationale hit, invalid outputs,
paired transitions, token counts, latency and peak process memory. Preserve
invalid outputs as invalid. This is a development component comparison on
provided cited abstracts, not an end-to-end RAG, source-truth or validated
hallucination-rate test. A favorable result needs a separately frozen SciFact
dev evaluation with a predeclared screen; dev pretraining contamination
remains a limitation. The false-source problem identified in EXP-048 is not
solved by output formatting.

The author's initial research instruction requires explanation and explicit
approval before costly inference. This preparation grants no run approval.
