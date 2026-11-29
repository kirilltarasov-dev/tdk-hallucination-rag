# EXP-051: One-call MLX constrained-JSON integration smoke

**Status: prepared, no inference authorized or run.** EXP-049 and EXP-050
remain incomplete technical runs with preserved partial raw logs. Do not
resume, overwrite or score them as efficacy studies.

## Purpose

Test only whether the corrected finite-choice JSON logits processor runs
through MLX-LM's chunked prompt prefill **and** its post-EOS lookahead with a
real pinned model. EXP-049 failed at the prompt-tail boundary; EXP-050 failed
after generating a complete-looking JSON text because MLX computed one
unconsumed lookahead past EOS. The updated processor handles both states.
Before this smoke, `experiments.check_finite_json_mlx_integration` must pass
using the real MLX-LM streaming loop, pinned Mistral tokenizer, chunked
prefill, and a zero-logit dummy model. That check loads no model weights.

## Frozen input and one call

The deterministic case is one SciFact **train** claim and its cited abstract,
chosen without reading its evidence label. Its claim and abstract do not
occur in EXP-049, EXP-050 or SciFact dev cited abstracts. Source text is
validated against the pinned SciFact archive and registry. The model receives
only the claim and numbered abstract sentences, never any annotation.

Call cached `mlx-community/Mistral-7B-Instruct-v0.3-4bit` revision
`a4b8f870474b0eb527f466a03fbc187830d271f5` once, with greedy decoding,
the frozen compact prompt and finite JSON alternatives, and a maximum of
64 generated tokens. The maximum budget is **one model call and 64 output
tokens**. No free-generation comparator, retries, repair prompt, changed
case, or automatic resume. Save the exact chat prompt, token IDs, generated
text, finish reason, token counts, time and process memory.

Technical pass requires: normal `stop` at EOS, generated token IDs exactly
equal to a predeclared JSON alternative, output text exactly equal to that
alternative, strict JSON/schema validity, and a valid literal source index
when a source is selected. A failure is preserved as an incomplete technical
run. A pass shows integration only: SciFact label accuracy, semantic support,
source truth and hallucination reduction are **not tested**. A later
multi-case EXP ID and separate authorization are required before comparing
model performance.

The author's research instruction requires the purpose and explicit approval
before expensive inference. Preparation and dummy-model checks are not
approval for this real-model call.
