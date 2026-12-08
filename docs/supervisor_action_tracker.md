# Supervisor Action Tracker

**Updated:** 2026-12-08. This tracks the P0 items in Róbert Lakatos's
improvement plan against the actual repository and current supervisor draft.
"Done" means the specified artifact or analysis exists and was locally
checked; it does not mean the TDK paper is ready to submit. P1 and P2 remain
separate research scope.

**New evidence, EXP-051–057:** finite-choice schema-constrained generation is
implemented and measured for the compact evidence task. A separate pinned
DeBERTa verifier is implemented and evaluated in EXP-055/056 and the frozen
external EXP-057 HealthVer study. Thus the distinct-verifier row below is now
Partial, not Open: the component exists, while historical S3 and
live Arena integration remain incomplete. Manuscript reporting is now updated in
v13. EXP-057 retained 20/56 correct
decisive Mistral verdicts and blocked 24/25 wrong ones; its predefined screen
is NOT_PASS. This does not close broad effectiveness, independent human
hallucination validation, or the title question. Both SciFact dev and
HealthVer test are spent evaluation data. See `docs/exp057_results.md`.
Counts later in this file remain explicitly dated snapshots, not a current
whole-thesis readiness percentage.

**Manuscript v13 (2026-12-01):** the 40-page revision expands the review to
35 cited sources, seven themes and a mechanism comparison table. Sections
2–6 span 23 pages and appendices eight. All sixteen v12 tables and three
figures are unchanged; all 40 final rendered pages were inspected. A focused
update closes **P1-49, P1-50 and P1-51 within their literature-artifact scopes**
(reference count/comparison, requested themes and Hungarian context).
This is not a new full 98-item audit. P0 remains **19 Done / 8 Partial / 1 Open**;
publication-version checks retain explicit limitations. See
`docs/tdk_v13_revision_notes.md` and `docs/tdk_v13_verification.json`.

**Manuscript v12 (2026-11-30):** completed component studies through EXP-057
are now reported in the abstract, methods, results, discussion, conclusion and
provenance appendices. The 44-page rendered document has sixteen captioned
tables, three figures and twelve cited references. All pages were visually
reviewed; original v11 and historical numeric tables are preserved. P0 remains
**19 Done, 8 Partial, 1 Open out of 28** (67.9% strictly closed within stated
row scopes). Reporting progress does not complete integration or establish
efficacy. See `docs/tdk_v12_revision_notes.md`.

The full 98-checkbox audit is now in
`docs/supervisor_plan_completion_audit_2026-11-17.md`. It supersedes earlier
percentage estimates: P0 has 10 Done, 14 Partial and 4 Open. With an explicit
Done=1 / Partial=0.5 / Open=0 convention, P0 planning progress is 60.7%; strict
completion is 35.7%. Neither is a measured percentage of remaining effort.

That checklist snapshot predates EXP-040–045. EXP-040 failed its utility and
retention screen. EXP-044's fresh authored transfer recovered six correct
drafts relative to the original NS policy, but its candidate-versus-S1 screen
is inconclusive because four S1 drafts are unscorable; all four false-only
sources still led to wrong released answers. EXP-045's AI-only semantic review
labels seven S1 drafts and four drafts per NS arm as containing false target
claims; this is retrospective and not independently human validated.
These results do not close broad
effectiveness, independent evaluation, distinct-verifier or demonstrator items.
The separate v8 manuscript incorporates EXP-032–045, measured EXP-044 latency,
Arena M1–M5 status and explicit limitations. It remains a supervisor draft,
not a submission-ready final paper. Completion percentages do not increase
merely because another experiment finished.

The v9 manuscript adds completed EXP-046, its failed coverage screen,
source-omission diagnosis, an architecture figure, a paired uncertainty figure
and nine cited references. EXP-046 retained only 1/77 correct S1 drafts and
abstained on 236/240 cases. All 76 correct-draft losses occurred at source
coverage or original-extraction validation. Its one released false-source
response remains unscorable under the frozen contract; zero scored wrong
answers is not factual reliability. The full run and analysis replay are
complete, but broad effectiveness and independent validation remain unmet.
See `docs/exp046_results.md`. No overall completion percentage is recalculated.

Arena M1 is now complete within the app-shell/loader scope; its recorded trace
preview is usable locally. P1-35, P1-36 and P1-39 have advanced from Open in the
dated audit to Partial (working initial app, M1 tests, verified screenshots).
M2 now also has a tested live S1/S2-style/NS interface and one actual local
integration round (`docs/arena_m2_results.md`). M3 now has the source editor,
six templates, insertion position and optional AI attacker, with 136 passing
Python tests and one actual four-call browser smoke (`docs/arena_m3_results.md`).
M4 adds the replay-validated proof graph, executed checks and source highlights,
with REFUTED and extraction-failure walkthroughs (`docs/arena_m4_results.md`).
All 144 Python tests and the M4 browser checks pass without new inference.
M5 now has local ledger/admission/QR acceptance, 154 passing Python tests,
100 explicit simulated rounds and 20 simultaneous read-only browser sessions
(`docs/arena_m5_results.md`). The complete Arena, five-passage collection, venue
access, actual audience validation and demo video are still open. These changes are
documented in `docs/arena_m1_results.md`; those software additions did not
change P0 completion. Subsequent document changes are reflected in the rows
below. Earlier percentages remain dated snapshots; the current P0 count is
reported separately, without extrapolating to P1/P2.

A row count after public release and v11 on 2026-11-26 gives **19 Done, 7 Partial
and 2 Open out of 28 P0 items** (67.9% strictly closed within each row's stated
scope; the v10 snapshot was 16 / 9 / 3). This is a count
of checklist items, not remaining effort or thesis readiness. P1/P2 and the
98-item total have not been fully re-audited; do not extrapolate this percentage
to the whole supervisor plan.

Version 10 closes three reporting tasks: completed versus future scope,
supplemental lexical metrics for the documented eligible subset, and exact
prompts in the local repository and manuscript appendix. Public publication,
unbuilt systems, and scientific effectiveness are separate requirements and
remain unmet. See `docs/tdk_v10_revision_notes.md`. A subsequent public
GitHub release closes the repository/licence row, adds the URL in v11 Own
Contribution, and validates the portable scorer/parser/rule subset in a
successful GitHub Actions run. This does not close distinct verifier,
hallucination-specific human validation, Docker inference, complete historical
telemetry, or comparative model uncertainty.

| P0 requirement | Status | Evidence or remaining work |
|---|---|---|
| Align title with measured work | Open | EXP-036/040 failed their retention screens; EXP-044 was inconclusive. EXP-046 now fails with 1/77 retained correct drafts and utility bounds [-0.592, +0.325]. v9 reports these limits. Title scope still needs supervisor agreement; general effectiveness and real-world validation remain unestablished. |
| Use a hallucination-specific metric for the title claim | Partial | EXP-039's AI-only analysis of 200 drafts found no established S3 advantage. EXP-045 separately labels false target claims in 7/24 S1 outputs versus 4/24 for each NS arm on fictional cases. Both are unvalidated assistant assessments; human confirmation remains zero. |
| Remove internal review/process wording | Done | v6 draft omits the review-version marker and approved-direction wording. |
| Move EXP identifiers out of the main text | Done | Main text uses descriptive system names; Appendix A maps identifiers. |
| Correct Section 4.3 evidence-miss logic | Done | The draft states that every 80%-noise question had relevant evidence and 27/29 semantic errors failed to use it. |
| Report hard-filter and fallback-rescue paired tests | Done | Exact p-values were independently recalculated from saved raw rows and included as development results. |
| Rewrite abstract around key outcomes | Done | v6 draft has a compact abstract with baseline, intervention, and transfer numbers. |
| Put unbuilt components in Future Work | Done for scope reporting | v10 Sections 3, 5.3, 6.1, 7 and 8 distinguish completed restricted studies, offline routing and local Arena checks from the unbuilt complete retrieval/selective pipeline and unverified venue/audience demonstration. The stale planned-study wording is corrected. This closes reporting, not implementation of those components. |
| Own Contribution in first person, supervisor role, repository URL | Done | v11 retains the itemized first-person contribution and Róbert Lakatos's supervisor role, and adds the verified public URL `https://github.com/kirilltarasov-dev/tdk-hallucination-rag`. |
| Label 80%-noise RGB as development | Done | v6 and README label all intervention results at 80% noise as development evidence. |
| Freeze method with tagged commit before new test | Done for completed frozen studies | EXP-029 retains its original freeze. EXP-046 used commit `8bb0d0f` and tag `exp046-freeze-2026-11-18`, verified before its approved 2026-11-26 inference. Future tests need separate freezes; this is not a public release. |
| Dataset versions, sizes, licences, hashes in paper table | Done for documented source files | v12 Appendix B adds SciFact and HealthVer counts, licences and original-source hashes. The retained RGB table records file counts, SHA-256 digests, roles, upstream commit and CC BY-NC-SA 4.0, following `docs/dataset_manifest.md`. Historical model revision uncertainty remains explicit. |
| State S3 assessor model and use distinct verifier model | Partial | EXP-055/056 implement and measure a pinned DeBERTa-v3-base MNLI/FEVER/ANLI verifier distinct from Mistral; EXP-057 completes external HealthVer component evaluation. Its retention screen fails. v13 reports the component methods, negative transfer and limitations. M6 presents all saved EXP-057 pairs in the Arena with raw-call export. Historical S3 still uses the generator, and live scientific integration remains incomplete; no general verifier effectiveness is established. |
| JSON-schema-constrained outputs and parse-failure reporting | Partial | EXP-051–057 implement and measure finite-choice constrained decoding for compact label/source/index outputs; EXP-057 has 204/204 valid outputs. This does not constrain every historical assessor, router or open-ended extractor schema. |
| RGB-compatible score plus EM and token F1 | Done for documented single-answer subset | v10 Section 5.13 and Table 11 report replay-verified EXP-030 EM/F1 on 288 single-answer-group questions per condition, normalization and alias handling. All four EM counts are 0/288. The 12 multi-group questions are explicitly excluded from these supplemental metrics and retained in RGB's 300-question denominator; no full-300 EM/F1 or hallucination-rate claim is made. |
| Hardware, p50/p95 latency, calls, tokens, peak memory | Partial | v8 Table 8 and surrounding text report EXP-044 hardware, mean/p50/p95 latency, calls, aggregate tokens and peak process MLX allocation. Historical runs lack full measurements and per-system memory is not isolated. |
| Paired exact McNemar, bootstrap interval, effect sizes | Done for existing paired score comparisons | EXP-026 and EXP-028 report paired transitions, percentage-point effects, exact p-values, and bootstrap intervals. |
| Keep development p-values separate from test claims | Done | v6 labels the 80%-noise tests as development evidence; EXP-028 is explicitly condition transfer on the same questions. |
| Public GitHub repository under code license | Done | The public repository `kirilltarasov-dev/tdk-hallucination-rag` is online, GitHub recognizes the MIT project-code license, and all 16 frozen/other tags were pushed. `THIRD_PARTY.md` and `data/rgb/LICENSE_RGB.txt` retain separate RGB CC BY-NC-SA 4.0 provenance. This is a source release, not an efficacy validation. |
| Locked dependencies and Docker image | Partial | `requirements-mlx-macos.lock` is a 43-package version snapshot; no Docker/Linux inference environment exists. |
| Complete question-level trace in JSONL | Partial | Historical raw rows are preserved and EXP-028 stores questions, contexts, assessments, answers, and stage timings; not every run stores full prompts, tokens, or memory. |
| Unit tests for scorer and parsers with CI | Done for portable target | GitHub Actions run `45839658993` passed on Ubuntu/Python 3.12 for 17 RGB scorer, historical parser and symbolic-rule tests. The full 170-test local suite passed in the pinned Python 3.12 environment; its EXP-046 preflight requires the local cached model. Neither suite measures neural extraction accuracy. |
| Publish prompts in repository and appendix | Done | The public `docs/prompt_catalog.md` and v10/v11 Appendix C retain 17 exact templates/shared components, including historical prototypes and annotation prompts with explicit scope. `docs/prompt_catalog_2026-11-26.json` records exact text and source hashes; all entries were checked against source and reconstructed from DOCX without text changes. v12 includes ten selected historical components and two exact scientific-claim prompts; omitted historical templates remain in the full public catalog and earlier manuscripts. |
| Architecture figure | Done for the restricted candidate | v9 Figure 1 shows neural extraction, independent answer parsing, validation, source checks and release policy; `docs/candidate_verifier_architecture.md` maps observed failures to implemented guards and remaining limits. It does not depict an unevaluated full retrieval/selective system as complete. |
| Remove duplicated noise table/figure; add comparative uncertainty plot | Partial | Duplicate figure was removed from v6; a multi-model uncertainty plot depends on additional model runs. |
| Number and caption tables | Done for v13 | Main tables 1–14 and appendix tables A1/B1/B2 have unique captions. All sixteen v12 tables retain identical XML; the new related-work comparison precedes them and cross-references are updated. |
| Taxonomy percentages and multi-label note | Done | Table 3 and its note specify denominators and label overlap. |
| IEEE references with DOIs and peer-reviewed versions | Partial | v13 has 35 cited sources, numbered by first appearance, with verified publisher metadata/DOIs or available source URLs. Thematic coverage and Hungarian context are added. CRAG remains an explicitly labelled preprint; Program of Thoughts venue is author-confirmed but its OpenReview record was inaccessible. Source-specific verification limits are recorded in `docs/tdk_v13_revision_notes.md`. |

## Immediate critical path

As of 2026-12-08, the one-shot external verification step is completed in
EXP-057 with NOT_PASS. v13 reports the component studies and completes the
scoped literature synthesis and condensation. M6 integrates the archived
scientific results into the demonstrator with full-population counts, outcome
filters, exact sources and decision traces; no new model calls or experimental
findings result. See `docs/arena_m6_results.md`. Live scientific verification,
retrieval, venue/audience validation and independent human validation remain
incomplete. P0 remains 19 Done / 8 Partial / 1 Open. Do not rerun adjusted
candidates on consumed SciFact dev or HealthVer test as fresh evaluation.
The following historical steps retain their stated limits; scientific
effectiveness remains open.

1. Freeze the evaluation protocol and repository state before any new model
   result; do not tune on new questions.
2. EXP-044 is complete, but its candidate-versus-S1 screen is inconclusive.
   EXP-045's assistant review and independent-review materials are complete.
   On 2026-11-18 the author reported that external reviewers are unavailable:
   human review remains unmet, not a prerequisite for restricted automatic
   studies or a task satisfied by assistant review. Preserve original labels
   and unvalidated AI provenance. EXP-046 completed 240 cases / 720 calls after
   approval and freeze verification. Its 1/77 correct-draft retention fails the
   joint screen. All 170 tests and full raw replay pass; these software checks
   do not establish effectiveness. Preserve the failure and diagnose transcription
   completeness in a separate development protocol, not by tuning this test.
3. Resolve the title/method choice with the supervisor: either implement and
   validate a genuinely symbolic decision layer and a hallucination-specific
   metric, or adopt a narrower title aligned with the completed contribution.
4. Arena M1 provides recorded exploration and M2 provides explicit local
   S1/S2-style/NS generation with auditable raw logs. M3 adds editable attacks
   and optional AI proposals. M4 exposes actual traces and extraction failures.
   M5 now persists rounds with separate outcome accounting and local admission
   controls. Next complete the five-passage demonstration collection and check
   venue access; attack success evaluation still requires a separate protocol
   and actual model runs on new inputs. Revise the
   manuscript around the measured scope. Publication, licensing, video and
   formal TDK formatting remain separate tasks.
