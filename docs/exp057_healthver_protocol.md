# EXP-057: Frozen complete-evidence agreement gate on HealthVer

## Objective and prospective decision

Test whether the complete-evidence independent NLI agreement gate selected
after the SciFact train diagnosis transfers to previously unused natural
health claims. This is evidence-relative classification with supplied
passages, not retrieval, free-answer QA, source truth verification, or a
measurement of the thesis-wide hallucination rate. EXP-046 remains NOT_PASS.
SciFact dev was consumed by EXP-054 and is not used here.

Freeze all inputs, code, policy and this protocol before any EXP-057 model
calls, using tag `exp057-healthver-freeze-2026-11-30` and a sealed manifest.
Author instruction: verify until a result permits moving forward. The
bounded local run was explained before execution; no paid API or new model
training is involved. There is one execution and no automatic retry.

## Dataset and selection

HealthVer, Sarrouti et al., *Evidence-based Fact-Checking of Health-related
Claims*, Findings of EMNLP 2021, https://aclanthology.org/2021.findings-emnlp.297/.
Use the official test CSV at authors' repository commit
`b5feab16b849e78164ef30ea4f41972ebebc42c8`. Attribution and CC BY 4.0
notice are retained in `data/external/healthver/README.upstream.md`.
The original test set has 1,823 pairs, 230 distinct literal claims, and
465 distinct literal evidence passages. Those counts and one first-row
format example were inspected before this protocol; no predictions or
class-performance results were inspected.

Selection never reads labels: sort all pairs by SHA-256 of
`EXP-057-v1|<id>`, greedily keep the first pair for each unused normalized
claim and unused normalized evidence, with a maximum of 230. Normalize by
Unicode NFKC, casefold and whitespace collapse. Exclude exact normalized
claim/evidence overlap with previous SciFact fixtures EXP-049 through
EXP-054, including complete sources and individual sentences. No length,
class-balance or outcome selection. Record all skipped IDs/reasons.
Semantic near-duplicates and pretraining contamination cannot be excluded.
This is a selected transfer subset, not an official full-test leaderboard
result. CSV labels are Supports -> SUPPORT, Refutes -> CONTRADICT,
Neutral -> INSUFFICIENT, used only after selection for scoring.

## Fixed systems and adaptation

Generator: cached Mistral-7B-Instruct-v0.3 4-bit MLX revision
`a4b8f870474b0eb527f466a03fbc187830d271f5`, temperature 0, max 64 tokens.
Use the EXP-053 explicit enum/null prompt and constrained finite JSON
decoder. HealthVer supplies a passage rather than SciFact's sentence list:
represent the entire unmodified passage as evidence unit 0 of source H<id>.
Adapt only the prompt's sentence wording to explicitly mean the entire
passage. This is a documented input/prompt adaptation, not an unchanged
end-to-end SciFact replication. There are three exact legal choices.

Verifier: `MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli` revision
`6f5cf0a2b59cabb106aca4c287eed12e357e90eb`, same pinned weights as
EXP-055/056, CPU four threads, float16 forward, float64 softmax logging.
Premise = complete supplied passage; hypothesis = claim; max 512 paired
tokens, no truncation. Overlength inputs remain in the denominator and
produce abstention in the gated system. Do not choose a sentence or window.

Baseline = Mistral label. Candidate = keep a decisive SUPPORT/CONTRADICT
baseline only when the independent NLI argmax agrees, otherwise abstain
(INSUFFICIENT). Original abstentions remain abstentions. Invalid generation
remains separately flagged and forces the primary screen INCONCLUSIVE.
Literal source-ID/index validation is a symbolic reference check; agreement
does not establish source credibility or formal semantic correctness.
No thresholds, prompt tuning, label remapping or calibration after results.

NLI is also run on eligible baseline-abstention cases for a separately
reported standalone-classifier diagnostic. These additional calls are
included in resource totals and cannot be used to claim routing efficiency.
Maximum budget: 230 Mistral calls, 230 NLI forward passes. Stop on runtime
failure, preserve partial output, do not score it as a completed study.

## Metrics and decision rule

Primary utility is +1 for a correct decisive verdict, -1 for an incorrect
decisive verdict, 0 for INSUFFICIENT (even when Neutral is the gold label).
Compare candidate minus baseline on the full selected N. Report retained
correct decisive answers and blocked wrong decisive answers with their
original baseline denominators, released-answer risk, coverage, confusion
matrices, per-class counts and ordinary three-way label accuracy separately.
These are benchmark-relative errors, not human-audited hallucinations.

Use a paired percentile bootstrap, 10,000 draws, seed 57019, resampling
question/topic_ip clusters with replacement and retaining every row in
each sampled cluster. Report the 2.5th and 97.5th percentiles of the
row-weighted utility difference. Exact duplicate claims and passages are
removed; residual cross-cluster medical/content dependence is a limitation.
This interval is conditional on the selected test subset, not a guarantee
for other domains. Retention uncertainty is separately described by a
Wilson interval (unclustered descriptive only).

PASS requires correct-decisive retention >= 0.80, mean utility difference
> 0, bootstrap lower endpoint > 0, at least 10 question clusters, and no
invalid generator outputs. NOT_PASS if retention < 0.80 or the utility
upper endpoint <= 0. Otherwise INCONCLUSIVE. With no baseline correct
decisive answers, invalid generation, or <10 clusters, use INCONCLUSIVE.
The 80% feasibility target is retained from earlier work, not lowered to
fit EXP-056. PASS is only evidence for this limited component transfer.

## Stopping and next action

Regardless of outcome, HealthVer test becomes spent evaluation data.
PASS permits documenting this candidate as supported under this supplied-
evidence condition and moving to demonstrator integration. NOT_PASS or
INCONCLUSIVE ends this candidate's current validation cycle; report the
coverage/error limitation and proceed with the thesis and demonstrator
without an effectiveness claim. A later substantially different research
proposal needs genuinely fresh evaluation; do not repeatedly repair this
method against HealthVer test until it passes.

Raw logs must include full prompts/evidence, token IDs/counts, NLI logits,
probabilities, model revisions, phase latency, memory scope, source hashes
and complete/failure receipts. Replay summaries without new inference.
