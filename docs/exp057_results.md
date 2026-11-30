# EXP-057: Complete-evidence agreement does not retain enough correct answers

**Completed 2026-11-30. Predeclared screen: NOT_PASS.** Frozen code and
protocol: commit `f7bc858`, tag `exp057-healthver-freeze-2026-11-30`.
All 204 Mistral calls and 204 independent NLI forward passes completed.
Raw-to-summary replay and all completed-artifact hashes verified without
new inference. There were no invalid generator outputs or truncated inputs.

## Question and method

The SciFact train study EXP-056 showed that complete context restored some
correct answers lost by sentence-only NLI. EXP-057 tested the resulting
agreement policy once on an external natural-claim dataset. The official
HealthVer test file was pinned before inference. A label-blind deterministic
selection retained 204 unique normalized claims and evidence passages,
covering 55 question clusters, from 1,823 pairs. Exact overlap with prior
SciFact fixtures was excluded; none was found. This is a selected subset,
not the official complete-test evaluation.

Mistral-7B-Instruct-v0.3 (MLX 4-bit, pinned revision, temperature zero)
returned a schema-constrained three-way decision about a supplied passage.
The separately trained DeBERTa-v3-base MNLI/FEVER/ANLI checkpoint received
that same complete passage and claim. The gate retained a decisive Mistral
verdict only when DeBERTa agreed; otherwise it returned INSUFFICIENT.
For HealthVer, the prompt explicitly treats evidence index 0 as the entire
passage. This documented format adaptation is distinct from the SciFact
sentence-selection task. See the [prospective protocol](exp057_healthver_protocol.md).

## Measured results

| Metric, full N = 204 | Mistral baseline | Mistral + NLI agreement | NLI alone, diagnostic |
|---|---:|---:|---:|
| Correct decisive verdicts | 56 | 20 | 30 |
| Incorrect decisive verdicts | 25 | 1 | 13 |
| INSUFFICIENT | 123 | 183 | 161 |
| Decisive coverage | 39.71% | 10.29% | 21.08% |
| Error fraction among decisive verdicts | 25/81 (30.86%) | 1/21 (4.76%) | 13/43 (30.23%) |
| Three-way label agreement | 114/204 (55.88%) | 94/204 (46.08%) | 98/204 (48.04%) |
| Mean selective utility | 0.15196 | 0.09314 | 0.08333 |

INSUFFICIENT may match a Neutral gold label; it is still an abstention for
selective utility. Utility was fixed before inference at correct decisive
+1, wrong decisive -1, INSUFFICIENT 0. This prevents correct Neutral
classification from concealing the loss of useful decisive answers.

The candidate retained **20/56 correct decisive answers (35.71%)**, far below
the predeclared 80% target, and blocked **24/25 wrong decisive answers (96%)**.
It removed 36 correct answers while removing 24 wrong answers. The paired
utility difference was **-12/204 = -0.05882**, with a 95% question-cluster
bootstrap interval **[-0.13171, +0.01734]** (10,000 resamples, seed 57019).
The interval does not establish a population utility decrease or increase;
the observed retention failure alone determines NOT_PASS. The unclustered
descriptive Wilson interval for retention is [24.46%, 48.81%], not a
cluster-adjusted inferential guarantee.

The selected gold distribution was 79 SUPPORT, 51 CONTRADICT and 74
INSUFFICIENT. Baseline-to-gate correct counts were 44 -> 15 on SUPPORT,
12 -> 5 on CONTRADICT, and 58 -> 74 on INSUFFICIENT. The entire confusion
matrices and per-case decisions are in the [saved summary](../results/processed/exp057_summary.json).

![Counts and paired utility uncertainty](../results/figures/exp057_healthver_transfer.png)

## Failure diagnosis and interpretation

A post-result count of the frozen ledger finds that 34 of the 36 lost
correct decisive answers received a neutral NLI verdict; two correct
SUPPORT answers received CONTRADICT. Twenty-nine losses were on gold
SUPPORT and seven on gold CONTRADICT. The standalone verifier also produced
161/204 INSUFFICIENT predictions and only 98/204 gold label agreements.
Its descriptive accuracy does not support treating this checkpoint as a
stronger medical-domain oracle than the generator. These observations do
not isolate whether the cause is training-domain mismatch, passage-level
reasoning difficulty, annotation differences or other factors.

The operational failure is explicit: uncertainty in either model becomes a
final abstention, so disagreement removes many correct generator decisions.
Providing full evidence and using a different model did not resolve this
failure in external transfer. There were no input truncations or JSON
failures to explain away the result. Syntax reliability and semantic
reliability remain separate outcomes.

The lower observed error fraction among released answers is real for this
selected sample, but accompanies a reduction in coverage from 39.71% to
10.29%. It cannot support a broad claim of improved answer usefulness or
general hallucination reduction. NLI-alone results are diagnostic; no
separate confirmatory test of its superiority was preregistered. The gate
only validates literal references and model agreement, not source truth or
an SMT proof. It is not a replacement evaluation of historical S0–S4.

## Resources and reproducibility

- Generator: 204 calls, 49,368 input tokens, 4,776 output tokens,
  114.814 seconds summed call time.
- NLI: 204 CPU forward passes, 14,015 paired tokens,
  27.732 seconds summed call time; four threads, float16 forward,
  float64 probability logging.
- Total model phases including loading: 144.743 seconds. Peak MLX process
  allocation: 4.708 GB. Whole-process macOS peak RSS: 4,999,888,896 bytes.
  These are cumulative process measures, not isolated incremental verifier
  memory. No computational-efficiency improvement is claimed.
- No source exceeded the 512-token NLI limit. No retries, threshold changes,
  new training, or model selection followed the results.

Raw data: `results/raw/exp057/`; source and model hashes:
`results/preparation/exp057_preflight.json`; processed ledger:
`results/processed/exp057_summary.json`; figure source:
`experiments/plot_exp057_transfer.py`.

```bash
HF_HUB_OFFLINE=1 .venv/bin/python -m experiments.exp057_healthver_transfer --check
HF_HUB_OFFLINE=1 .venv/bin/python -m unittest tests.test_exp057_healthver tests.test_finite_json_choice -q
```

## Decision and bounded next work

This result ends the present candidate's validation cycle. HealthVer test
and SciFact dev are spent evaluation data; do not adjust thresholds, prompts,
models or release rules on them and present a subsequent pass as independent.
The original thesis direction and title have not been changed by this run.

Proceed with documenting the measured safety/coverage tradeoff and the
separate development-only context effect. The immediate deliverable is a
thesis results/discussion update that reports both findings and their scopes.
A demonstrator can show the baseline alongside this explicitly conservative
experimental mode, with evidence and visible abstentions; it must not present
the mode as a validated general improvement. Independent human hallucination
annotation, source credibility, stronger symbolic reasoning, and end-to-end
RAG effectiveness remain unresolved. A different method would be a new
research proposal needing new development and genuinely fresh evaluation,
not a quick repair to this test.

## Dataset citation and limitations

Mourad Sarrouti, Asma Ben Abacha, Yassine Mrabet, and Dina Demner-Fushman.
2021. *Evidence-based Fact-Checking of Health-related Claims*.
Findings of EMNLP. https://aclanthology.org/2021.findings-emnlp.297/.
CC BY 4.0 per the pinned authors' README; see `THIRD_PARTY.md`.
No independent reassessment of HealthVer's human labels was conducted here.
Semantic near-duplicate claims, residual cross-question dependence and
pretraining contamination remain possible. Results concern supplied
evidence classification in this selected health-domain subset.
