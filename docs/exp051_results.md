# EXP-051: One-call constrained-JSON integration smoke

EXP-051 completed on 2026-11-30 after explicit author approval for one real
model call. Source and input were frozen at commit
`c266eba7dc054c8614de69ad77eb0de17ee76f82`, tag
`exp051-one-call-smoke-freeze-2026-11-29`. The run used one SciFact train claim
and its cited abstract, disjoint from the EXP-049/050 development fixtures and
SciFact dev cited abstracts. The prior EXP-049 and EXP-050 partial logs remain
unchanged and incomplete.

**Technical gate: PASS.** The pinned Mistral 7B MLX model made one constrained
call and stopped normally at EOS. The generated token sequence exactly
matched one predeclared JSON alternative; the decoded text matched the same
alternative; the JSON was valid under the compact schema. The selected label
was INSUFFICIENT, so no source sentence was cited; the null source reference
is valid for that alternative. The raw-to-summary replay passed with zero
additional model calls. There was no retry or case substitution.

The call used 439 input tokens and 23 output tokens, took 1.235 seconds, and
reported 4.631 GB peak MLX process allocation. These are measurements of this
single call, not a latency benchmark. The output cap was 64 tokens.

This pass establishes only that the corrected logits processor works through
MLX-LM's prompt prefill and post-EOS lookahead on one actual model call. This
case was selected without consulting its gold evidence label, and no label
accuracy, semantic support, source truth, or hallucination reduction was
measured. The compact single-sentence choice is a component test on supplied
SciFact citations, not a complete RAG or neuro-symbolic verifier.

Raw artifacts: `results/raw/exp051/{manifest,call,attempts,complete}`.
Processed technical summary: `results/processed/exp051_technical_summary.json`.
Reproduction without inference:
`HF_HUB_OFFLINE=1 .venv/bin/python -B -m experiments.exp051_one_call_decoder_smoke --check`.

The next justified experiment is a fresh, frozen multi-case comparison of
ordinary and constrained compact output on different SciFact train claims,
with paired format, label and rationale measures. It requires a distinct EXP
identifier and approval before model inference. Even if format reliability
improves, source credibility must be evaluated separately.
