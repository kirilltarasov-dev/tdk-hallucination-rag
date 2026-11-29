# Verification reliability development after EXP-048

## Motivation

EXP-048 found ten invalid V3 extractions among thirty new five-passage cases,
including six with contract-correct S1 drafts. The target-complete policy also
released four of five false-source-only drafts. These are distinct failure
modes: output format/provenance validation and evidence credibility. Neither
can be declared fixed by changing the source-coverage rule.

## Structured output feasibility

The installed `mlx-lm` `stream_generate` accepts a `logits_processors`
argument through `generate_step`. Inspection of the installed package found
no bundled arbitrary JSON-schema or grammar decoder, and `outlines`,
`lmformatenforcer`, `guidance`, `xgrammar` and `jsonschema` are absent from the
current MLX virtual environment. This is an environment observation, not a
claim that no external library could support guided output.

`src/verification/finite_json_choice.py` is a **development-only primitive**
for a finite list of complete, prevalidated JSON strings. It restricts each
next token to a prefix of one authored alternative, allows EOS only after a
complete alternative, and requires an explicit completion check after
generation. Unit tests cover branch points, truncation rejection, duplicate
keys, nonstandard JSON constants, and the actual MLX logits mask. There were
no model calls. Because V3 contains arbitrary source quotations, strings and
arrays, this finite-choice primitive **does not constrain V3 to its schema**
and does not close the strict JSON-output requirement. It is suitable only for
a later, explicitly designed closed-choice extraction or routing task.

The next format experiment should compare a frozen compact extraction schema
with the current V3 on *new* cases. Its prompt, decoder, token cap, schema
validity endpoint, downstream correct-draft retention, false releases and
latency must be declared before inference. Merely producing valid JSON is not
evidence that extracted facts are correct. A general constrained JSON decoder
would require a supported grammar implementation or an additional dependency,
which has not been selected or tested here.

## Source provenance and corroboration

`src/verification/source_provenance_candidate.py` is a separate
development-only evidence boundary. A caller supplies manifest bytes and an
expected SHA-256 digest pinned **outside** retrieved document text. The
manifest records exact source IDs, content hashes, origin groups and origin
URIs. Changed or unregistered passages are excluded. A narrow finite-grammar
comparator then requires at least two distinct registered origin groups for
the same target winner before releasing an unchanged draft; conflicting
attested target claims block release. There were no model calls and this
candidate is not connected to the frozen S0–S4 or EXP-046/048 policies.

The registry has to be curated and sealed independently of question answers.
Populating it from synthetic authored truth labels or from the same generated
answer would leak the oracle and invalidate an efficacy study. A hash proves
that text matches a pinned snapshot. The origin group and URI are assertions
made by the curator; they require their own authentication and independence
audit. Two independently registered publications can repeat the same false
claim, so corroboration still does **not** establish factual truth. A unit
test deliberately demonstrates this residual failure. Requiring two sources
also loses coverage when a genuine claim has only one reliable source, as in
the current clean synthetic family. These tradeoffs must be measured rather
than hidden.

For a Scientific Literature Assistant, the next corpus step is to select a
small set of traceable publisher or institutional documents, archive exact
source bytes and bibliographic metadata, define origin groups before
questions are written, and identify any known corrections/retractions. A
reviewer should independently label a small set of claims and source support.
Only then can a prospective poisoning or corroboration experiment distinguish
source-internal agreement from independently adjudicated truth.

## Status

The new components are code-level candidates with unit evidence only. They
are not measured interventions and do not change any historical result.
EXP-046 remains NOT_PASS; EXP-048 remains a development diagnosis. No
additional inference experiment is authorized or run by this document.

The frozen EXP-048 runner's `--check` repeats its original preflight over a
dynamic list of all Python files and local Arena leakage-check artifacts.
Adding unrelated source files after the run changes that preflight report.
`experiments/exp048_verify_saved.py` instead checks the exact source-hash list
sealed before the run, the run manifest, completed raw hashes, call order and
raw-to-summary replay. It passed with zero model calls after the present
development files were added. The original runner and EXP-048 records were
not modified.
