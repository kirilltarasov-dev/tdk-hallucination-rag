# EXP-055: Independent NLI check of saved SciFact train citations

**Status: preparation only; no NLI inference authorized or run.** EXP-054's
one-time SciFact dev result is frozen and will not be used to tune this
candidate. The objective is to test a genuinely separate neural verifier on
the train-only EXP-053 cases where Mistral often missed contradictions.

Use the pinned DeBERTa NLI model and label map in
`docs/exp055_nli_model_audit.md`. The input is the exact cited sentence as
premise and the claim as hypothesis. The model never sees SciFact gold labels
or other source sentences. The prepared fixture contains **34 unique pairs**
from the 60 saved ordinary/constrained arm outputs over 30 train claims.
Duplicate pairs share one forward pass. No Mistral regeneration occurs. Cases
with invalid saved output or INSUFFICIENT/no citation receive no NLI call.
Maximum **34 sequence-classification forward passes**, with deterministic
evaluation, max 512 input tokens, no tuning, retries or replacement pairs.

For every pair save input text, token IDs/count, truncation flag, raw logits,
softmax probabilities, argmax label, runtime and model weight SHA256. The NLI
label is entailment → SUPPORT, contradiction → CONTRADICT, neutral →
INSUFFICIENT, using the pinned `id2label` map without a confidence threshold.
The symbolic gate keeps a saved Mistral SUPPORT/CONTRADICT output only when
the independent NLI label agrees; otherwise it returns INSUFFICIENT. A saved
Mistral INSUFFICIENT stays INSUFFICIENT. The gate never changes a citation or
promotes an unsupported label. Evaluate the constrained saved arm as primary
and the ordinary saved arm as secondary, using the same NLI pair outputs.

Report SciFact-label agreement, by-label counts, correct-label retention,
wrong-label blocks, correct-label blocks, abstentions and paired transitions
for saved Mistral, NLI on the selected citation and the gate. For a case with
no cited sentence, NLI-only is unscorable. A correct INSUFFICIENT answer is
an abstention under this task contract, not evidence of factual truth. Keep
gold-rationale hits separate from label correctness. This is development
diagnosis; no threshold may be selected and tested on SciFact dev after its
EXP-054 use. Any efficacy claim needs an independent evaluation set.

NLI on one selected sentence may miss multi-sentence evidence; FEVER/NLI
training may not transfer to biomedical SciFact. The separate model checks
semantic relation to supplied text, not document credibility or end-to-end
hallucination rate. The author's rule requires explicit approval before
the 34 NLI forward passes. Downloading and hashing pinned weights for
preflight does not itself authorize inference.
