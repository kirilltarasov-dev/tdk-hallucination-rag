# EXP-056: Matched complete-abstract versus sentence NLI control

Prepared on 2026-11-30 before any complete-abstract model outputs. The author
approved trying the proposed 21-pair context control. EXP-055 found that
single-sentence NLI often blocked correct Mistral labels. Some selected
sentences omit entities or conditions present earlier in their abstracts.
This motivates a test of missing context, without assuming that it is the
only cause of the failures.

## Intervention and fixed controls

Use the same pinned DeBERTa model, tokenizer, CPU, four threads, float16
forward computation and argmax label mapping as EXP-055. Reuse EXP-055's
saved single-sentence logits and decisions. Replace the premise with the
**entire selected source abstract**, retaining the claim as hypothesis.
Concatenate all original abstract sentences in their recorded order with a
single separating space. Do not add titles, gold annotations, selected
rationale indices, generated explanations or other documents. Model choices
were already inspected in train-only development; this is a mechanism test,
not a fresh confirmatory evaluation.

There are 23 distinct claim/selected-abstract pairs in the EXP-055 inputs.
Exactly 21 fit within 512 tokens under the pinned pair tokenizer. Exclude the
two longer pairs before inference, record their identities and lengths, and
report both compared conditions only on the same eligible cases. No silent
truncation, replacement, retry or automatic resume is allowed. Repeated
abstract pairs share one output. Maximum **21 forward passes**, with no
Mistral generation and no reuse of SciFact dev for inference or tuning.

The EXP-055 numerical aggregation problem is handled prospectively:
preserve float16 model logits and argmax, but compute logged softmax in
float64 from those logits. This changes neither the model forward pass nor
the decision rule. Record input token IDs, attention masks, exact text,
logits, precision, probabilities, labels and per-pair runtime.

## Predeclared analysis

Keep the same symbolic gate: retain the saved Mistral SUPPORT/CONTRADICT
verdict only if NLI agrees; otherwise return INSUFFICIENT. Do not replace a
wrong Mistral verdict with NLI's opposite label. Primary arm is the saved
finite-choice Mistral output; ordinary is secondary. Both arms share cases
and many NLI outputs and are not independent replications.

For each arm, report the matched case denominator and every exclusion.
Compare saved Mistral, sentence NLI, abstract NLI, sentence gate and abstract
gate: label agreement, by-gold-label counts, wrong non-abstaining verdicts and
INSUFFICIENT outputs. Report correct-Mistral retention and wrong-Mistral
blocks for both gates, NLI label transitions, and a per-case ledger. Retain
both beneficial and harmful changes. Do not infer utility from error blocks
alone, or choose a threshold after seeing outcomes. There is no confidence
threshold in this test and no predeclared superiority claim.

An abstract-level NLI decision does **not** establish that the originally
selected sentence alone supports the claim. The evidence scope has widened;
any later demonstration must show the appropriate context and avoid marking
the original sentence as verified based solely on abstract agreement. The
two excluded longer abstracts limit generalization. These train results do
not measure source truth, realistic retrieval or an independently validated
hallucination rate, and do not reverse EXP-046 or EXP-054 findings.
