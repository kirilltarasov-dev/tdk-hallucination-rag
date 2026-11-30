# EXP-056: Complete abstract context for independent NLI

Completed on 2026-11-30 after the author approved the proposed 21-pair
context control. Protocol, input selection and analysis were frozen at
`67426ae`, tag `exp056-full-abstract-freeze-2026-11-30`. All 21 new NLI
forward passes completed without retry or truncation, and exact raw-to-summary
replay passed. No Mistral generation or SciFact dev inference occurred.

## Controlled comparison and denominators

The same pinned DeBERTa weights, tokenizer, CPU, float16 forward computation,
four threads and argmax decision were used as in EXP-055. The single selected
sentence was replaced with its full abstract in original sentence order.
Sentence-condition outputs were reused from EXP-055. Logged probabilities
were computed in float64 from unchanged float16 logits to avoid the earlier
aggregation rounding problem; probability precision does not affect argmax.

There were 23 distinct claim/selected-abstract pairs. E053-119 required 520
tokens and E053-1268 required 718; both were excluded before inference because
the pinned model supports 512. The remaining 21 pairs supplied 20 matched
cases per Mistral arm. Each arm also excludes saved outputs without a cited
sentence or with invalid formatting. The per-case exclusions are included in
the summary. These are **selected train subsets**, not all 30 EXP-053 cases;
both arms share cases and NLI calls and are not independent replications.

## Primary: saved finite-choice Mistral arm

| Measure on the same 20 cases | Mistral alone | Sentence NLI gate | Abstract NLI gate |
|---|---:|---:|---:|
| Correct non-abstaining verdicts released | 11 | 2 | 8 |
| Wrong non-abstaining verdicts released | 9 | 0 | 1 |
| INSUFFICIENT outputs | 0 | 18 | 11 |
| All SciFact label agreements, including correct INSUFFICIENT | 11 | 6 | 11 |
| Retention of the 11 correct Mistral verdicts | 11/11 | 2/11 | 8/11 |
| Blocks among the nine wrong Mistral verdicts | 0/9 | 9/9 | 8/9 |

Complete context restored six correct Mistral verdicts previously blocked by
sentence-only NLI. It also introduced one wrong release, E053-1236, whose
SciFact label is INSUFFICIENT. Correct retention increased from 18.2% to
72.7%, while wrong releases increased from zero to one. Relative to Mistral
alone, the abstract gate withheld eight of nine wrong verdicts and three of
eleven correct verdicts. The result is a measured coverage/error tradeoff,
not a free improvement: overall three-class label agreement remains 11/20,
and only nine of twenty cases receive a non-abstaining verdict.

The standalone NLI label agreement increased from 10/20 on sentences to
14/20 on abstracts. This includes labels that disagree with Mistral; the
predeclared gate abstains on disagreement and does not substitute an NLI
correction. The direct NLI result is therefore distinct from the gate result.

## Secondary: saved ordinary Mistral arm

| Measure on its 20 matched cases | Mistral alone | Sentence NLI gate | Abstract NLI gate |
|---|---:|---:|---:|
| Correct non-abstaining verdicts released | 11 | 5 | 8 |
| Wrong non-abstaining verdicts released | 9 | 0 | 2 |
| INSUFFICIENT outputs | 0 | 15 | 10 |
| All SciFact label agreements | 11 | 9 | 10 |
| Correct Mistral retention | 11/11 | 5/11 | 8/11 |
| Wrong Mistral blocks | 0/9 | 9/9 | 7/9 |

Three correct verdicts were restored, and two wrong releases appeared
(E053-1236 and E053-154, both gold INSUFFICIENT). Standalone NLI agreement was
13/20 in both context conditions. Thus the primary NLI agreement gain is not
uniform across sentence selections, and the secondary gate's overall label
agreement remains below the Mistral baseline.

## Interpretation and limits

The results support missing context as a mechanism behind **some** EXP-055
over-abstention: the only model-input change was sentence versus complete
abstract, and correct verdict retention increased on matched cases. They do
not establish missing context as the only cause, or establish a successful
general hallucination-reduction method. Increased context also caused wrong
releases. No statistical superiority threshold was predeclared for this
development control, and no post hoc threshold is used to declare success.

The source of evidence has widened. An abstract-level NLI agreement cannot
be presented as verification of the originally selected sentence in isolation.
Any future demonstrator must show the relevant abstract context. Labels are
compared with SciFact annotations, and INSUFFICIENT covers both true unknowns
and withheld correct evidence verdicts. Source truth, realistic retrieval and
independent human hallucination annotation remain unevaluated here. EXP-046
remains NOT_PASS and the EXP-054 dev split remains spent for evaluation.

The 21 calls consumed 6,205 input tokens in total and 8.79 seconds of summed
per-pair time (including tokenization, excluding model loading). These are
descriptive measurements, not a system efficiency benchmark. The next
scientifically useful step is to freeze a complete-context candidate with
explicit handling of overlength sources and evaluate its retention/error
tradeoff on a new, predeclared independent set. Repeatedly changing the rule
on these already observed claims would not confirm the thesis hypothesis.

## Artifacts

- Protocol: `docs/exp056_full_abstract_nli_protocol.md`.
- Raw model outputs: `results/raw/exp056/`.
- Summary and matched-case ledger: `results/processed/exp056_summary.json`.
- Figure: `results/figures/exp056_context_tradeoff.png`.

```sh
.venv/bin/python -m experiments.exp056_full_abstract_nli --check
.venv/bin/python -m experiments.plot_exp056_context
```

These commands replay or visualize saved data without new model inference.
