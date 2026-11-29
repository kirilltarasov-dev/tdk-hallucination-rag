# SciFact source and development fixture audit (2026-11-29)

The official [AllenAI SciFact repository](https://github.com/allenai/scifact)
links to the [dataset archive](https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz).
This repository pins the downloaded archive by SHA-256
`11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be`
and preserves it at `data/external/scifact/data.tar.gz`. The URL's `latest`
component may change; future downloads must match the pinned hash or fail.
The official [license file](https://github.com/allenai/scifact/blob/68b98a56d93e0f9da0d2aab4e6c3294699a0f72e/LICENSE.md)
is copied verbatim next to the archive. Claims and evidence annotations are
CC BY 4.0; corpus abstracts belong to S2ORC and are ODC-By 1.0. Credit:
Wadden et al., *Fact or Fiction: Verifying Scientific Claims* (2020),
[arXiv:2004.14974](https://arxiv.org/abs/2004.14974), and the S2ORC corpus.
Any public reuse of the data must retain this attribution and license notice.

The pinned archive contains 5,183 abstracts, 809 train claims, 300 dev claims
and 300 test claims. In train, 304 claims have no annotated evidence; the
remaining cases contain 616 SUPPORT and 341 CONTRADICT rationale annotations
(some claims have multiple rationales). All train evidence document IDs exist
in the corpus, and their sentence indices are in range. No dev/test evidence
labels were inspected during this preparation. SciFact test gold labels are
not public according to its README.

`data/external/scifact/source_manifest.json` records an exact text hash for
all 5,183 abstract sentence lists, generated without claim labels. Its SHA-256
is `4460bc0351c4bdb1abd8ab91ffd25d7cbacddd2e7d2805710ef9e0389eecb1d7`.
The `origin_group` is only a distinct S2ORC document ID and `origin_uri` is
an internal dataset identifier. Neither authenticates a publisher or proves
that two abstracts are independent studies. The registry detects source text
insertion or alteration relative to the pinned archive; it cannot establish
whether the abstract's scientific claims are true.

The EXP-049 development fixture uses 60 deterministic **train** cases, twenty
per SUPPORT, CONTRADICT and no-annotated-evidence category. Selection seed:
49029. It uses the dataset's cited abstracts rather than a real retriever.
Eligible cases have at most five abstracts and 25 total sentences. Positive
and contradictory cases include at least one one-sentence gold rationale.
Selected train claim IDs and normalized claim texts do not overlap dev;
selected cited abstract IDs do not overlap any dev cited abstract ID. The
separation check used dev IDs, claim strings and cited abstract IDs only.
Future dev evaluation must freeze the method before looking at dev outcomes.

This dataset measures support or contradiction **relative to abstracts**.
An empty evidence annotation is not proof of factual falsity or complete
absence of evidence. The development fixture is not an end-to-end RAG
benchmark, a source truth oracle, or an independently adjudicated hallucination
rate. Preparation and audit involved zero model calls.
