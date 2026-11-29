# EXP-049: Compact constrained evidence selection on SciFact train

**Status: preparation only. No model inference has been authorized or run.**
This is a diagnostic component study, not a replacement for the failed
EXP-046 evaluation and not a claim of general hallucination reduction.

## Objective

Test whether a finite-choice JSON decoder eliminates malformed extraction
outputs while preserving the small model's ability to identify a supporting
or contradicting sentence in natural scientific abstracts. EXP-048 found
10/30 V3 outputs invalid under its long JSON schema. EXP-049 changes the
model's task to a compact, closed-choice evidence label and citation. It
therefore cannot be interpreted as a direct V3 repair or an end-to-end RAG
comparison.

## Dataset and leakage control

Use the exact official SciFact archive with SHA-256
`11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be`.
The claims and evidence annotations are CC BY 4.0; the S2ORC abstracts are
ODC-By 1.0. The locally stored license and archive are pinned. The provided
`cited_doc_ids` supply candidate abstracts; this is **not retrieval quality**
and must not be described as a realistic retriever.

The deterministic development fixture has 60 claims from SciFact **train**:
20 SUPPORT, 20 CONTRADICT and 20 with no annotated evidence (called
INSUFFICIENT here). Cited abstracts for selected train cases share no document
ID with the SciFact dev cited abstracts. Train claim IDs and normalized claim
strings also do not overlap dev. Only dev IDs, claim strings and cited document
IDs were used for this separation; dev evidence labels and rationales were not
used. Dev remains a future held-out evaluation and must not be inspected for
case-level performance before a method is frozen. SciFact absence of an
annotation is a dataset label, not a proof that no scientific evidence exists.

Each chosen case has one to five cited abstracts and at most 25 sentences in
total. SUPPORT/CONTRADICT cases include at least one single-sentence gold
rationale. The one-sentence output scheme cannot express all SciFact
multi-sentence rationales; future studies must report that limitation.
The complete SciFact abstract registry was generated from the pinned corpus
before model outputs. It uses document IDs and exact abstract text hashes to
detect changed or inserted text. S2ORC document IDs do not authenticate
publishers or establish independence or factual truth.

## Matched calls

Use pinned `mlx-community/Mistral-7B-Instruct-v0.3-4bit`, revision
`a4b8f870474b0eb527f466a03fbc187830d271f5`, greedy sampling. On each
case, make two independent calls with **identical** claim, ordered abstract
sentences and user prompt; alternate call order across cases:

1. `free_compact`: ordinary greedy decoding, 64-token maximum.
2. `constrained_compact`: greedy decoding with a token-prefix logits mask
   permitting only the complete predeclared JSON alternatives and then EOS,
   64-token maximum. Reject a truncated sequence or text that is not an exact
   alternative. Alternatives enumerate the three fields `label`, `source_id`,
   `sentence_index`: one INSUFFICIENT choice and SUPPORT/CONTRADICT for every
   supplied sentence. They use only input source IDs and sentence positions,
   never gold annotations.

At most 120 unique model calls and 7,680 generated tokens. Record exact prompt,
chat token IDs or reproducible chat text, output text, token counts, timing,
memory and call order. No retries, repair prompts, selection of better output,
or rerun after seeing results. Preserve a partial raw log if interrupted.

## Measures and interpretation

For both arms report JSON parseability, schema/choice validity, exact
SciFact-label agreement among all 60 cases, abstention/INSUFFICIENT frequency,
and gold single-sentence rationale hit for SUPPORT/CONTRADICT cases. Invalid
outputs remain invalid; they are not converted to wrong labels or refusals.
Report per-label and paired case transitions, plus input/output tokens, latency
and peak process memory. Cite selected source ID and sentence index, then
verify the literal sentence against the pinned corpus. Literal citation
validity is distinct from semantic support and from real-world truth.

This train-only diagnostic has no confirmatory success screen. If the closed
choice helps without unacceptable label/rationale loss, freeze the candidate
and declare separate primary endpoints before any SciFact dev evaluation.
The dev split is public, so even that is limited by possible model pretraining
contamination; it is not an independent human hallucination assessment.

The author's research rule requires the scientific purpose and explicit
approval before costly inference. Preparation and tokenizer-only checks do
not grant run approval.
