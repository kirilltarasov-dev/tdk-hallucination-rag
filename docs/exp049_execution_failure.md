# EXP-049 execution interruption (2026-11-29)

EXP-049 was explicitly authorized for at most 120 calls and started from the
frozen preparation at commit `d9ce3ce827c76c62383dda4ab08457c90825a9c2`,
tag `exp049-compact-freeze-2026-11-29`. The run **did not complete**. No
case-level result or processed efficacy summary exists.

The pinned model loaded from cache. On the first of 60 cases, the ordinary
`free_compact` call completed and was saved. The next `constrained_compact`
attempt failed before emitting its first token. The exclusive raw directory
contains one completed call, three attempt events (ordinary start, constrained
start, constrained failure), zero completed case rows, a run manifest and a
failure record. These records are preserved; no attempt is deleted, replaced,
or silently retried. `results/raw/exp049/failure.json` reports zero completed
cases, one completed call and `automatic_resume: false`.

Cause: the development logits processor assumed that MLX-LM passed the full
prompt token history on its first invocation. The installed MLX-LM
`generate_step` prefilled most prompt tokens in chunks and passed only the
remaining prompt tail to that processor. The guard therefore raised
`ValueError: Token history is shorter than frozen prompt`. This is an
implementation/integration failure, not evidence that the model cannot
perform the scientific task or that constrained output works.

A separate candidate correction records the first observed prompt tail and
counts only tokens appended after it. A unit test simulates chunked prefill;
it does not replace a real model smoke test. The frozen EXP-049 source and
fixture remain identifiable by the tag. Any inference with this correction
requires a new experiment ID, new train cases disjoint from EXP-049 and dev,
a new freeze, bounded authorization and full raw logs. EXP-049 itself must
remain an incomplete run. No EXP-046/048 result changes.
