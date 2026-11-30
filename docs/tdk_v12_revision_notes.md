# TDK manuscript v12 revision notes

Date: 2026-11-30. This is a documentation revision, not a new experiment.
No inference was run and no raw results, labels, frozen criteria or prior
manuscripts were changed. The approved title is preserved.

## What changed

The separate `deliverables/TDK_Research_Paper_v12_Kirill_Tarasov.docx` brings the
abstract, methods, results, discussion, conclusion and future work into line
with completed component research through EXP-057:

- EXP-048 target-coverage and rule-only development diagnosis, including
  retained-correct losses and false-source controls.
- Preserved EXP-049/050 integration failures, EXP-051 technical gate, the
  confounded EXP-052 prompt comparison, and corrected train controls.
- EXP-054 frozen SciFact dev comparison: structural output validity is
  separated from label agreement and rationale hits (new Table 12).
- EXP-055 sentence-level independent NLI and the offline probability recovery;
  EXP-056 complete-abstract control on matched train cases, including new errors.
- EXP-057 frozen HealthVer transfer, all three diagnostic policies, correct
  retention, coverage, utility uncertainty, resource scope and NOT_PASS
  (new Table 13 and Figure 3).

The result is an account of measured failure mechanisms and bounded tradeoffs.
The document does not claim general hallucination reduction, reliable source
truth or a completed scientific-literature retrieval system. The historical
S0–S4 implementation and the independent NLI component remain distinct.
SciFact dev and HealthVer test are explicitly consumed evaluation data.

Appendix B adds scientific source counts, licences and original file hashes.
Appendix C includes ten exact historical prompt components and the two current
scientific-claim templates. All seventeen historical components remain in the
public full catalog and v10/v11; none of their experimental records is replaced.
The twelve references are cited in first-appearance order.

## New reference verification

The SciFact and HealthVer bibliographic metadata was checked against the
primary ACL Anthology records and BibTeX. The verifier reference identifies
the actual released checkpoint rather than attributing its training to an
unverified paper.

- Wadden et al., *Fact or Fiction: Verifying Scientific Claims*, EMNLP 2020,
  pp. 7534–7550: https://aclanthology.org/2020.emnlp-main.609/
  DOI: `10.18653/v1/2020.emnlp-main.609`.
- Sarrouti et al., *Evidence-based Fact-Checking of Health-related Claims*,
  Findings of EMNLP 2021, pp. 3499–3512:
  https://aclanthology.org/2021.findings-emnlp.297/
  DOI: `10.18653/v1/2021.findings-emnlp.297`.
- Moritz Laurer, checkpoint model card, revision
  `6f5cf0a2b59cabb106aca4c287eed12e357e90eb`:
  https://huggingface.co/MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli/blob/6f5cf0a2b59cabb106aca4c287eed12e357e90eb/README.md
  Accessed 2026-11-30. Its reported MultiNLI, FEVER-NLI and ANLI training
  does not establish scientific-domain superiority.

## Verification

`docs/tdk_v12_verification.json` records final hashes and checks. Authoring used
the managed document runtime (Python 3.12 and python-docx); rendering used the
packaged `render_docx.py` and bundled LibreOffice. PDF and page PNGs were
internal QA artifacts, not additional deliverables.

- 44 rendered pages; appendices occupy pages 36–43 (eight pages).
- All 45 pages of the initial layout were visually inspected. The final
  correction fixed a table label wrap and removed the isolated dataset-table
  overflow page. Changed final pages 2, 8 and 38 were inspected again. Other
  content is pixel-identical under the page shift; footer numbers changed.
- All 52 contents entries match the final rendered heading pages.
- Sixteen tables have unique captions: 1–13, A1, B1 and B2; three figures.
- Historical numeric tables 2–11 match v11 OOXML unchanged. The original v11
  SHA-256 is `803865b9434af3ae44ddd2baaf096f9dc240ed3b30d85e52c7f8be75795a8bbc`.
- Tables 12 and 13 were checked cell-by-cell against the EXP-054/057 summaries.
  Completed EXP-054/056/057 artifact receipts still match their source hashes.
- All twelve included prompt components reconstruct exactly from DOCX.
- Twelve numbered references are all cited in first-appearance order.

To rebuild with the managed document Python, from the repository root:

```sh
python docs/update_tdk_v12.py --output /tmp/tdk-v12-rebuilt.docx
python docs/update_tdk_v12.py --output /tmp/tdk-v12-rebuilt.docx --pages docs/tdk_v12_pages.json
```

The builder refuses an existing output during initial construction. Render a
rebuilt file and verify pagination in its actual environment before delivery;
font or renderer changes may alter page numbers.

## Remaining scope

This is a current working manuscript, not a submission-readiness certification.
The P0 row count remains 19 Done, 8 Partial and 1 Open out of 28. The distinct
verifier is now reported, but historical S3/Arena integration remains incomplete.
The broader literature synthesis and published-version check remain partial.
The main analytical discussion spans approximately 28 pages (pages 5–32),
above the faculty's recommended 15–25-page range; editorial condensation is
still needed. The appendices are within the stated maximum range.

Independent human validation, title/findings agreement, venue/audience demo
checks and the other scoped tracker gaps are not closed by this revision.
No new method was tuned on the consumed evaluation splits.
