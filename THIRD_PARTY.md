# Third-party materials

The project code is available under the MIT license in `LICENSE`. That license
does not relicense third-party datasets, model weights, or dependencies.

HealthVer test data in `data/external/healthver/healthver_test.csv` and the
derived EXP-057 fixtures and evidence excerpts retain the upstream Creative
Commons Attribution 4.0 International (CC BY 4.0) license. The authors are
Mourad Sarrouti, Asma Ben Abacha, Yassine Mrabet and Dina Demner-Fushman,
*Evidence-based Fact-Checking of Health-related Claims*, Findings of EMNLP
2021, https://aclanthology.org/2021.findings-emnlp.297/. The upstream notice is
preserved in `data/external/healthver/README.upstream.md`, with pinned
commit, URLs and byte hashes in `data/external/healthver/source_manifest.json`.
The original test CSV is unmodified; EXP-057 selects and reformats pairs,
maps the three label names, and adds model outputs and evaluation metadata.
License: https://creativecommons.org/licenses/by/4.0/.

The files `data/rgb/en_refine.json`, `data/rgb/en_fact.json` and
`data/rgb/en_int.json` are byte-identical to selected files from the RGB
benchmark by Chen et al. at upstream commit
`65ec39e40e7dc9abb50e9bf1b4f32be3f6f16615`. The benchmark's
Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International
(CC BY-NC-SA 4.0) license applies to them. Its license text is retained in
`data/rgb/LICENSE_RGB.txt`; hashes and provenance are in
`docs/dataset_manifest.md`. Researchers using the RGB data must follow that
license, including its attribution, noncommercial and share-alike terms.

The pinned Mistral model and other packages are external dependencies. Model
weights are not stored in this repository. Their respective licenses apply
when downloaded or used. Research outputs containing excerpts from RGB remain
subject to the applicable upstream rights; the MIT project-code license does
not override those rights.
