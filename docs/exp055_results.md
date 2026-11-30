# EXP-055: Independent NLI on saved SciFact train citations

All 34 approved NLI forward passes completed on 2026-11-30. The experiment
used 30 EXP-053 SciFact **train** claims and their saved ordinary/finite-choice
Mistral citations. Repeated claim/sentence pairs shared one forward pass.
No Mistral calls or SciFact dev evaluation occurred. Protocol and sources
were frozen at `f96ccb6250f591b6ff7542864031657380c2d659`, tag
`exp055-independent-nli-freeze-2026-11-30`.

The independent model was
`MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli` at revision
`6f5cf0a2b59cabb106aca4c287eed12e357e90eb`. It received only the selected
sentence as premise and the claim as hypothesis. The predeclared gate kept
a Mistral SUPPORT/CONTRADICT verdict when NLI agreed and otherwise returned
INSUFFICIENT. It did not replace Mistral's wrong label with the NLI label.

## Processing failure and audited recovery

The original runner stopped **after all 34 calls were saved**, while checking
the probability sum for aggregation. The safetensors header contains 202
F16 tensors and one I64 tensor; CPU softmax probabilities were also rounded
to float16. The frozen 1e-5 sum tolerance rejected this ordinary rounding.
The largest observed sum error was 0.00024890899658203125.

All 34 raw probability vectors exactly matched a fresh float16 softmax
calculation on their stored logits. A separate recovery script recomputed
probabilities in float64 in derived copies, then applied the original frozen
aggregation. No logits, argmax labels, policy rules, input pairs or raw files
changed. There is no probability threshold in the predeclared decision rule,
so this numerical repair cannot alter a decision. No new model calls were
made. The original `failure.json` remains in the raw directory; the recovery
manifest records hashes of the original and recovered artifacts. The
recovered summary, rather than the original failed runner's summary, is the
result used below.

## Predeclared result

Here a non-abstaining verdict means SUPPORT or CONTRADICT. A correctly
predicted INSUFFICIENT contributes to task label agreement but does not count
as retaining an evidence-backed answer. The primary analysis uses the saved
finite-choice arm; ordinary is the predeclared secondary analysis.

| Measure on 30 train cases | Finite-choice + NLI (primary) | Ordinary + NLI (secondary) |
|---|---:|---:|
| Saved Mistral label agreements | 18/30 | 18/30 |
| Gated label agreements | 12/30 | 15/30 |
| Correct non-abstaining verdicts retained | 2/12 | 5/12 |
| Correct non-abstaining verdicts blocked | 10 | 7 |
| Wrong non-abstaining verdicts blocked | 10/10 | 10/10 |
| Wrong non-abstaining verdicts still released | 0 | 0 |
| Final INSUFFICIENT outputs | 28/30 | 24/30 |
| Unscorable saved outputs | 0 | 1 |

No incorrect non-abstaining verdict survived the gate in this sample, but
coverage collapsed: the primary arm released only two of thirty cases. The
16.7% correct-verdict retention (2/12) is a substantial utility failure. This
is not evidence for a successful end-to-end intervention or a human-validated
hallucination rate. The secondary arm retained 41.7% (5/12), also losing many
correct labels. The two arms share cases and NLI predictions and must not be
treated as independent replications.

The 34 unique pair outputs comprised 22 neutral, ten contradiction and two
entailment decisions. None of the sentence inputs was truncated. Sum of pair
times was 3.73 seconds on CPU, including per-pair tokenization; it excludes
model loading and does not establish end-to-end computational efficiency.

## Post-run retention diagnosis

Among the eight gold-CONTRADICT claims with an ordinary citation, NLI called
all eight CONTRADICT; on the finite-choice citations it called six of eight
CONTRADICT and two INSUFFICIENT. The other two CONTRADICT claims in each arm
had no valid cited sentence and were outside that NLI denominator. These
selected train-subset counts cannot be compared directly with EXP-054's
2/14 dev result as an improvement estimate.

For gold-SUPPORT claims with citations, NLI agreed on only 2/10 ordinary and
1/10 finite-choice cases. The remaining cases were neutral. Merely increasing
a confidence tolerance will not explain this: the gate uses argmax with no
confidence threshold. The joint correct-label-and-annotated-rationale count
was eight before/four after the gate for ordinary, and four before/two after
for finite-choice; these are post-run diagnostics, not primary outcomes.

There is a material information difference: Mistral saw all supplied abstract
sentences, while NLI saw just the selected sentence. For E053-1268 the claim
is about alcohol, but the selected conclusion mentions only increasing
"consumption"; the first abstract sentence identifies alcohol. For E053-47
the selected sentence omits the CRISPR context named earlier in the abstract.
This is qualitative evidence for missing context in some cases, not proof
that adding context will repair all neutral verdicts. SciFact gold rationales
may rely on surrounding context and are not exhaustive independent
judgments of single-sentence entailment.

A tokenizer-only audit found 23 distinct claim/selected-abstract pairs; 21 fit
within the pinned NLI model's 512-token limit and two exceed it (maximum 718).
A justified next development control is to compare sentence and complete
abstract premises on the matched eligible subset, reporting exclusions and
refusing silent truncation. It must preserve EXP-054 dev as spent evaluation
data. Source credibility remains outside NLI's capability and needs separate
evidence.

## Artifacts and reproduction

- Raw inference and original failure: `results/raw/exp055/`.
- Recovered predeclared summary: `results/processed/exp055_recovered_summary.json`.
- Numerical audit and manifest: `results/processed/exp055_probability_recovery.json`
  and `results/processed/exp055_recovery_manifest.json`.
- Post-run case ledger: `results/processed/exp055_retention_diagnostic.json`.

```sh
.venv/bin/python -m experiments.exp055_recover_aggregation --check
.venv/bin/python -m experiments.exp055_retention_diagnostic --check
```

Both commands replay stored data without model inference. The original
frozen runner is preserved, including its overly strict numerical check.
