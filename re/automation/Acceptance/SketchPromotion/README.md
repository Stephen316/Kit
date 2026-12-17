# Offline sketch promotion diagnostic

This independently authored research tool records the current public decoder's
sketch qualification boundary. It never changes grammar or promotes a document.
Use the [findings](Findings.md) and [registered experiments](Experiments.json).

## Inputs and trust

Use an explicitly trusted source checkout and its complete committed revision.
The tool executes that checkout's Python decoder. Select discovery inputs through
the existing corpus/investigator pipeline before exporting a local manifest.
Keep raw inputs, selection receipts and reports local. Never select sealed cases
for this diagnostic. Role declarations are checked before input intake, but the
caller remains responsible for authenticating selection eligibility.

The local manifest contains `role: "discovery"`, `split_receipt_sha256` identifying
the selection receipt, and a nonempty `samples` array. Every sample contains
`role: "discovery"`, an absolute `path`, and the input's `sha256`.
Do not add raw CAD, vendor listings or private paths to this directory.

## Run

Use the pinned Python runtime used by the retained pipeline:

```sh
python re/automation/Acceptance/SketchPromotion/Run.py \
  --root /trusted/decoder --revision 418054187812fcd21d275d172081b2cc7ef10eaa \
  --manifest /private/Discovery.json --output /private/NewReport.json
```

The output path must be unused. The tool hashes each input before decoding,
checks committed source identity before and after each run, and checks loaded
decoder module locations. Each input runs in two fresh isolated Python processes.
Complete neutral JSON hashes and diagnostic facts must agree across the repeats.
The report records tool hashes, source fingerprint and manifest binding.

An exit of zero means diagnostic recording succeeded. `portable_complete` remains
false and `native_acceptance` remains `not_established`. Reports contain structural
paths, class counts and scalar types, but no scalar values or private paths.
An error returns one without publishing a report. Retain the failed command and
its sanitized error type locally; investigate before rerunning.

## Verification

`ProcessProof.json` records the actual retained discovery execution.
The complete suite discovers the process cases under
`tests/Research/SketchPromotion/`. Existing merge-queue planning, shards and
completeness reporting execute them; no separate workflow or unit tests are added.
Current-head hosted CI, configured approval and queue acceptance remain required.
