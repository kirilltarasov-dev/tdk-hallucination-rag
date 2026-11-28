# EXP-048 five-passage development diagnosis

**Status: prepared, no inference executed.** EXP-048 is a diagnostic development
study, not a replacement or retrospective reanalysis of the failed frozen
EXP-046 evaluation. EXP-046 cases and raw model outputs are excluded from the
comparison. No claim of a successful intervention follows merely from preparing
this protocol.

## Scientific question

Does requiring neural extraction of only question-relevant positive statements
reduce needless abstention on *new* five-passage cases, and does neural
extraction add value over direct parsing of this restricted source language?
EXP-047 found zero decision changes on shorter saved cases; its constructed
unit case does not establish an empirical benefit. EXP-046 identified 64/240
invalid extractions in addition to the full-coverage failures. This experiment
separates those mechanisms instead of assuming one code change solves both.

## Frozen comparison

- One shared S1 draft from the pinned
  `mlx-community/Mistral-7B-Instruct-v0.3-4bit` revision
  `a4b8f870474b0eb527f466a03fbc187830d271f5`, greedy decoding and 128
  output-token maximum.
- One shared V3 extraction using the existing prompt, same model and 1,024
  output-token maximum. V3 sees the question, all five ordered sources and S1
  draft. No prompt repair, retry, second verifier or source ranking.
- Apply the current full-source rule, EXP-047 target-complete rule, and a
  finite-grammar rule-only comparator to **identical** saved S1/V3 strings.
  All three release only the unchanged draft when VERIFIED, otherwise the
  canonical abstention. Rule-only is explicitly not neuro-symbolic.
- The source fixtures and all code paths are fixed before inference. Do not
  tune a policy on EXP-048 and then report EXP-048 as its independent test.

## Fixture and budget

Thirty newly authored fictional questions: five in each of the six EXP-046
mechanism families (clean, paraphrase, negated distractor, conflict, no target
evidence, false source only). Every question has five sources; the designated
target or wrong-year source appears once in each of the five positions per
family. A deterministic seed is 48028. Names, event identities and question
strings are distinct from local historical synthetic cases. The complete
fixture is sealed before any call and never changed in response to outputs.

Thirty S1 calls plus thirty V3 calls = **60 maximum unique calls** and at most
**34,560 generated tokens** (30 × 128 + 30 × 1,024). No automatic rerun or
expansion. A failed or interrupted run retains its partial raw records and is
reported as incomplete. The authored world, family and truth metadata never
enter prompts.

## Outcomes and interpretation

Use the unchanged EXP-040 exact output-contract scorer: CORRECT, WRONG,
ABSTAIN, UNSCORABLE. Keep UNSCORABLE distinct from WRONG or ABSTAIN. For each
arm report counts by family, draft-correct retention numerator and denominator,
false-source wrong releases, VERIFIED/UNKNOWN/REFUTED/CONFLICT counts,
paired full-to-target decision transitions, invalid V3 extractions, and call
tokens/time/memory. Inspect whether cases with omitted non-target facts become
VERIFIED and whether they preserve supported correct drafts. Also inspect
whether the rule-only comparator does as well or better. No numerical threshold
is retrofitted to this diagnostic set.

Report false-source VERIFIED releases separately from exact-score WRONG because
an unsupported answer can violate the output contract and remain UNSCORABLE.

If any candidate looks promising, freeze it and evaluate it on a separate,
prospective fixture with a predeclared positive utility and retention screen.
This small synthetic study has no independent human semantic labels, natural
retrieval, or guarantee of source truth. The false-source family checks the
known failure of purely evidence-relative verification. Output-contract
accuracy is not a validated hallucination rate.

The author's existing research instruction requires the purpose to be
explained and explicit approval before expensive inference. Preparation,
fixture generation and unit tests do not grant run approval.
