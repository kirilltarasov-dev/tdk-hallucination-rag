# TDK manuscript v13 revision notes

Completed 2026-12-01; literature inspection began 2026-11-30.

The separate v13 expands the literature synthesis and shortens repeated
method/result explanations. It preserves the approved title and research
direction. This is a documentation revision, with no new experiment,
inference, retuning or alteration of raw results.

## Changes

- Expanded from 12 to 35 cited references, numbered by first appearance.
  Seven thematic subsections connect earlier work to this study's mechanisms
  and limitations. New Table 1 compares mechanisms and evaluation scope,
  without ranking scores from incompatible benchmarks.
- Added the requested surveys, robustness studies, adaptive retrieval,
  verification, program/logic reasoning and statistical references. HuLU and
  Hungarian GPT work provide domestic research context; no Hungarian model
  evaluation or connection to the supervisor's group is invented.
- Identified Yoran et al. as closely related evidence of useful-context loss
  under NLI filtering. The manuscript does not claim that failure class as
  new, or claim superiority over published methods.
- Reduced analytical paragraph text from 7,550 to 5,045 whitespace-delimited
  words, excluding table cells and appendices. This count includes headings
  and captions; it is not the whole-document word count.
- Final render: 40 pages, 17 tables, three figures and 54 contents entries.
  Sections 2–6 span pages 5–27; appendices span pages 32–39 (eight pages).
  These page spans do not certify every faculty formatting requirement.

## Verification

All 40 final page PNGs were visually inspected. The overflowing draft
contents page was corrected before final rendering. Heading page numbers
were checked against the final PDF, including an exact-line check for
Abstract to avoid matching a bibliography URL. Split tables repeat headers.

All sixteen v12 tables have byte-identical table XML in v13; the new related
work table precedes them. Main captions/cross-references are renumbered
1–14, followed by A1/B1/B2. All three embedded images and all twelve exact
prompt components are unchanged. All 35 bibliography entries are cited in
first-appearance order. SciFact and HealthVer result cells were additionally
checked against processed summaries; completed raw-file hash receipts for
EXP-054/056/057 were verified. Original v12 remains unchanged.

The receipt is `docs/tdk_v13_verification.json`. Content inputs and the
builder are `docs/tdk_v13_related_work.json`,
`docs/tdk_v13_condensed_paragraphs.json`,
`docs/literature_sources_v13_2026-11-30.json`,
`docs/tdk_v13_pages.json` and `docs/update_tdk_v13.py`. Run the builder from
the repository root with a new output path; then render, update the contents
using `--pages`, and render/verify again. The builder refuses to replace an
existing document during initial construction.

## Source verification and limits

The source manifest records 23 additions, checked URLs, access dates,
relevance limits and downloaded-evidence digests. Checks covered publisher
metadata and abstracts, with specific passages checked where needed; this
is a focused narrative synthesis, not a systematic review or reproduction.
Downloaded publisher pages/PDFs were working verification material and are
not redistributed in the repository. Hashes identify the consulted bytes;
dynamic pages may return different bytes on later access.

ACL records, PMLR, NeurIPS, Springer and publisher-deposited Crossref metadata
support the new bibliography. Ji's published author list is used rather
than a later arXiv revision. Huang's survey is cited as ACM Transactions on
Information Systems, 2025, with its published DOI. Official ICLR program
pages verify Yoran and RECOMP as 2024 papers; the latter uses the published
title including “Context Compression.” Their accessible arXiv links remain
in the bibliography. OpenReview HTML/API was inaccessible during checking.
Program of Thoughts' TMLR 2023 venue is supported by the author record and
repository bibliography, without an independently read OpenReview record.
CRAG remains explicitly an arXiv preprint because a peer-reviewed version
was not verified. HuLU has a publisher URL rather than an invented DOI.
The 35 references include a checkpoint model card and a preprint; they are
not described as 35 peer-reviewed publications.

## Focused supervisor checklist update

This updates only the following rows of the historical 98-item audit; it
does not recompute all P1/P2 statuses or a whole-thesis readiness percentage.

| Item | Current status | Evidence and scope |
|---|---|---|
| P1-49 | Done for literature artifact | 35 cited sources, seven thematic subsections and Table 1. |
| P1-50 | Done for requested thematic coverage | All named method/survey/statistics families appear in Sections 2.1–2.7 and the bibliography. No claim of exhaustive review. |
| P1-51 | Done for domestic research context | HuLU and Yang et al.'s Hungarian GPT research in Section 2.6, references 31–32. No unsupported supervisor-group attribution. |

P0 remains 19 Done / 8 Partial / 1 Open. Its bibliography row remains Partial
because publication-version verification still has the limitations above.
The failed correct-answer retention screens remain explicit. Scientific
component integration into the demonstrator, independent human semantic
validation, title/result agreement and other scoped tracker work are not
closed by this revision.
