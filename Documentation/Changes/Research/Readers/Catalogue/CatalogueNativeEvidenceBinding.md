# Catalogue native source evidence binding

Catalogue SOLIDWORKS decode jobs now stage the capture report beside their accepted receipt and selected native bundle.
Each new decode job has a new identity. Existing capture jobs, results and receipts remain unchanged.
Jobs without a report keep their previous unqualified evidence behavior.

The report reader accepts at most 16 MiB and retains the existing 200,000-node and 64-level metadata limits.
It checks the selected dependency, report digest and size, case identity, bundle role, archive roster and source digests.
Repeated filenames across cases cannot select another case's observations.
Contradictory or oversized evidence fails the decoder job explicitly.

The decoder records source measurements and bounded comparisons in `native_source_evidence`.
Unique feature and sketch names are compared for presence only.
Eligible typed extrusion lengths are compared with the native primary depth using declared millimetre tolerances.
The comparison does not infer operation, reference-frame, direction, complete topology or complete inventory equivalence.
Missing or ambiguous names and scalar mismatches remain unresolved findings.
Each source permits at most 4,096 comparison witnesses; larger comparisons fail explicitly.

Fresh-process observations require the selected accepted case's `native_verified` flag and matching recorded verification mode.
New standalone captures record the verification mode returned by the native verifier in the accepted case.
Earlier accepted cases without a recorded mode and same-process document reopens remain observations without independent source qualification.
Body count, volume, centre of mass and bounds remain source measurements.
The design-only reader's body placeholders do not establish matching measured geometry.
All native-only records, missing definitions and other unproven acceptance requirements remain unresolved.
`portable_complete` remains `false`; `native_acceptance` remains `not_established`.

## Saved plan compatibility

New SOLIDWORKS plans record native evidence version 1 and bind the report to
each decode job. Plans saved before that field was introduced retain their
original decoder job identifiers and input bindings on resubmission.

The [queue compatibility finding](../../../../Gotchas/Research/Authoring/Catalogue/SavedPlanReportBindingVersion.md)
records the failed candidate and the unchanged report-equality verification.

## Offline replay

Use the existing pinned Python runtime and an unused output directory.
The replay reads the ledger in read-only mode and verifies stored object hashes.
It stages new decoder sessions and invokes the real decoder worker without a CAD process.

```powershell
python re/solidworks/CatalogueEvidence/Replay.py --store /path/to/Store --report REPORT_SHA256 --output /unused/output
```

Repeat `--report` to include multiple reports. `--limit` bounds the number of replayed bundles.
The output retains staged sessions, decoder results, source fingerprints and `Summary.json`.
An original capture and report must remain available in the named object store.
A report absence or a failed source binding stops the replay.
This command does not change the original controller or qualify a converted output.

## Verification

The process coverage exercises the actual decoder worker with retained native input.
It covers observation attachment, wrong case, source digest, missing observations, duplicate cases, oversized reports, structural limits, artifact mismatch and conflicting verification mode.
Additional cases retain ambiguous names and contradictory primary depths as unresolved findings.
Both offline decoder invocations passed for a missing accepted mode and a matching recorded fresh-process mode. The former retained the independent inventory gap.
These fixtures exercise qualification logic without measuring native acceptance.
Actual capture replay results are recorded in the [research evidence](../../../../../re/solidworks/CatalogueEvidence/Findings.md).
Remote PR CI, configured review and merge-group acceptance remain separate requirements.

## Bounded completion record

The owning automation register records the satisfied bounded exit and exact approved implementation revision.
The completion audit preserves broader semantic, native conversion and queue acceptance requirements.
Final documentation-head CI and configured review precede project closure.
