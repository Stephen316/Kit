# Disjoint validation of registered decoder rules

The standalone research gate freezes the registered decoder rules and their
exposure history before it compares new retained native cases. Earlier worker
holdout counts do not establish this independent qualification.

## Run the gate

Use the pinned Python environment and an existing evidence directory. Keep its
`Exposure.sqlite3` database across rule revisions, failures and repeat runs.
Run `re/automation/InferenceGrid/Authoring/Independent/IndependentRules.py`.
The gate reads the supervisor configuration. It does not update the supervisor
or launch a vendor application.

Create a selection JSON document with these fields:

- `supervisor`: the absolute path to the existing supervisor configuration
- `runner`: its clean, revision-pinned research registry checkout
- `exposure_roots`: one entry per registered worker, each containing an array
  of absolute directories for all its prior native challenge reports

The gate also reads the worker configurations, plans, progress, receipts and
configured challenge, experiment, control and input roots. Supply supplemental
roots for experiments outside those configured directories. An incomplete
exposure inventory holds the affected worker's rules.

```sh
python -B IndependentRules.py EVIDENCE --output FREEZE.json freeze SELECTION.json
python -B IndependentRules.py EVIDENCE --output RESULT.json verify BASELINE SNAPSHOT.json
```

Replace `BASELINE` with the digest in `FREEZE.json`. Use unused report paths.
`SNAPSHOT.json` must name retained catalogue cohorts with accepted controller
capture receipts, archives and fresh-process native measurements.

## Qualification boundary

The gate tracks normalized cases, controller sources, native checkpoints,
archive hashes and resolved-feature stream hashes. Training exposure and failed
validation attempts persist. A new baseline does not make consumed evidence
unseen. A later freeze records training ownership even when an earlier
validation reserved the same input.

Case identities exclude generated execution programs and normalize equivalent
integer and decimal values. Rebuilding an execution descriptor does not create
a new semantic case. Complete exposure identities remain in SQLite; the frozen
record binds their counts and sorted-inventory hashes within the shared
metadata limit.

Each rule requires two disjoint native cases. Every saved state must reproduce
the complete registered field roster on repeated decoder execution. Values,
units, semantic owners and independent driving edits must agree with the
reopened native observations. A contradiction holds the frozen rule, including
on subsequent invocations. Changed pins or report rosters invalidate the freeze.

Exit code `3` means held requirements. Exit code `0` means the listed research
rules passed this gate. Other failures do not publish a qualification report.
The report keeps `native_acceptance` as `not_established`. This source-reader
comparison does not qualify a writer or an editable cross-format conversion.

## Verification

The [retained-evidence note](../../../../../../re/automation/Acceptance/IndependentRules/RetainedEvidence.md)
records implementation `0c82684583ad94d314fac02e926a44120f4116fa`.
The freeze recorded 38,811 identities per worker. Two verifier processes
returned identical held reports with exit code 3. All 12 registered projections
matched native owners on already exposed inputs in a separate smoke run.
Zero rules qualified independently; each still needs two disjoint native cases.
The complete suite includes command-process coverage for empty registries,
unknown baselines and preservation of existing reports. Native evidence remains
external to hosted CI. Merge-group acceptance and production qualification are
separate gates.
