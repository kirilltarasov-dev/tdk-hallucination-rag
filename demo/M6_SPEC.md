# Arena M6: recorded scientific claim verification

Date: 2026-12-08. Software integration only, not a new experiment.

Add a separate read-only Scientific evidence mode using the completed EXP-057
HealthVer archive. Display all 204 selected claim/passage pairs in their saved
order, with five outcome filters: correct retained, correct withheld, wrong
withheld, wrong retained, and baseline abstention. Correct/wrong are relative
to the existing benchmark label, not a new human judgment or source-truth test.
Keep full-population results visible when filtering individual examples.

Show the verbatim claim and complete supplied passage, the Mistral label and
literal citation, the independent DeBERTa NLI label, the final agreement-gate
label, and the benchmark annotation. Explain the deterministic gate branch
from saved labels. The classifier generated no natural-language rationale;
do not invent one or equate model agreement with a symbolic entailment proof.
Neutral/INSUFFICIENT is not contradiction. Show saved NLI scores only with an
explicit note that they are uncalibrated model probabilities.

Pin fixture, summary, manifest and both raw call files by SHA-256. Join by
validated ordered identities, resolve literal source references, recompute
NLI argmax/softmax and the gate, and compare to every archived ledger row.
Provide per-case JSON export with original calls, benchmark metadata and source
hashes. Loading, filtering and export must not call a model, load model weights,
download resources, write research artifacts or insert rounds into SQLite.
This portable display check does not replace tokenizer-level experiment replay.

Display the failed 80% retention screen and the measured coverage/error tradeoff.
The view is archived evidence classification, not live scientific retrieval or
a validated general literature assistant. Historical S0–S4 and the fictional
symbolic pipeline remain distinct. No changes to frozen experiment files.

Acceptance: all 204 cases and five groups, exact aggregate counts, false release
and correct-answer loss visible, corrupted archives rejected, identity/citation/
logit/ledger mismatches rejected, gate independent of gold labels, verbatim
export, navigation without calls, desktop/mobile layout and existing recorded
mode regression. Preserve software acceptance evidence separately from EXP data.
