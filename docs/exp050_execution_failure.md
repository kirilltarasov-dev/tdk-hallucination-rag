# EXP-050 execution interruption (2026-11-29)

EXP-050 was approved for at most 120 calls and started from frozen commit
`bd8447355167df5fe8a81511171118a55b35fc3d`, tag
`exp050-chunked-prefill-freeze-2026-11-29`. Its fresh train fixture shares
no claims or cited abstracts with EXP-049 or SciFact dev. **The run did not
complete a case and has no processed scientific result.**

The pinned model loaded. On the first case, one ordinary call completed and
was saved. The constrained attempt generated a complete-looking compact JSON
text in its partial output, then raised `ValueError: Generated prefix is not a
valid JSON alternative`. MLX-LM's `generate_step` calculates the next token
before `stream_generate` observes that the current token is EOS and stops.
The processor saw a complete JSON token sequence **followed by EOS** during
this unconsumed lookahead and rejected it. The failed attempt's partial text
is retained in `results/raw/exp050/attempts.jsonl`; it is not promoted to a
completed call or scored case. One ordinary call, three attempt events and
zero case rows are preserved, with `automatic_resume: false`.

The proposed correction is to permit only EOS during this post-EOS lookahead
after an exact completed JSON choice. A non-inference test must cover that
extra processor invocation. Because EXP-050 was frozen before execution, do
not edit its raw records, resume it, or treat the partial JSON as a measured
outcome. First perform a separately identified, fresh **one-call integration
smoke** before preparing another multi-case study. No EXP-046/048 result
changes, and no model-quality conclusion follows from this failure.
