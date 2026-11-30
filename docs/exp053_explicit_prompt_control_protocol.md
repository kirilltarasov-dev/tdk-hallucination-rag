# EXP-053: Exact-enum prompt control for compact SciFact output

**Status: preparation only; inference not authorized or run.** EXP-052 showed
60/60 valid finite-choice outputs but 0/60 valid ordinary outputs. Inspection
found that the shared prompt omitted exact label strings and the null-field
rule. Most ordinary outputs expressed `SUPPORTS`/`CONTRADICTS` or cited a
sentence with `INSUFFICIENT`. A post hoc alias analysis showed no clear label
advantage (32/60 ordinary versus 33/60 constrained). This control addresses
that specific prompt confound. EXP-052's frozen metrics remain unchanged.

## Objective and design

Compare ordinary and finite-choice decoding with an identical, explicit
prompt that says the only labels are `SUPPORT`, `CONTRADICT`, and
`INSUFFICIENT`; the latter requires `source_id:null` and
`sentence_index:null`, and evidence labels require one listed source and
zero-based sentence index. Use the same pinned
`mlx-community/Mistral-7B-Instruct-v0.3-4bit` revision
`a4b8f870474b0eb527f466a03fbc187830d271f5`, greedy decoding, same
claim and ordered cited abstracts in both arms. Alternate arm order. The
finite-choice alternative set remains fixed by the cited sentences and does
not see gold labels. No repair prompts, retries, or case replacements.

Use 30 newly selected SciFact train claims, 10 each SUPPORT, CONTRADICT, and
INSUFFICIENT. Their claim IDs, normalized claim strings and cited abstract IDs
do not overlap EXP-049/050/051/052 or SciFact dev. This uses the remaining ten
eligible CONTRADICT cases under the strict exclusion rules; the sample is
small and development-only. Gold labels and rationales are used only after
both calls for scoring. No SciFact dev evidence labels have been consulted.

Budget: at most **60 unique calls and 3,840 generated tokens** (64 output
tokens per call). Save full prompt, chat text, token IDs/text, stop reason,
token counts, call time and peak MLX process memory. A failure leaves raw logs
and makes the run incomplete; there is no automatic resume. Preflight checks
the pinned corpus, provenance manifest, model revision, tokenizer choice
roundtrip, exact prompt and dummy MLX streaming path before inference.

## Measures and interpretation

Predeclare valid JSON/schema/exact choice, SciFact-label agreement among all
30 cases, single-sentence rationale hits among 20 evidence cases, invalid and
INSUFFICIENT outputs, by-label counts, paired transitions, token/time totals
and peak MLX process memory. Malformed/truncated output remains invalid, not
silently relabeled. The main diagnostic is whether explicitly instructing
both arms removes EXP-052's ordinary-arm format failure. A constrained-format
advantage would still be a component-level finding, not proof of semantic
entailment or hallucination reduction. No success threshold is retrofitted
from EXP-052. Sample size and public-data contamination limit inference.

This is cited-abstract evidence selection, not a live retriever or source-
truth test. Only after development choices are frozen should SciFact dev be
used once for held-out evaluation. The author's research rule requires
separate explicit approval before these 60 model calls; preparation does not
authorize inference.
