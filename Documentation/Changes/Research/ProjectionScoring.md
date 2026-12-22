# Compare reserved projection pairs

Use the [version 7 reservation](ProjectionReservations.md) and its original
evidence store. Keep the approved capture checkout separate from the
training registry. The capture checkout must register the reserved rows
and written specifications at a clean revision. Use only a supervised,
authorized private capture outside training scans. This command never
schedules work or changes the scalar catalogue.

Run from the trusted research checkout with an unused output path outside
the store. Supply the original designs, clean frozen reader, clean capture
checkout and current sealed registry catalogue.

```powershell
python -IB re/automation/InferenceGrid/Authoring/Independent/ScoreProjection.py owner.json designs.json C:/Reader C:/Capture C:/Training/Scalars/Generation/ScalarCatalogue.json C:/IndependentEvidence result.json --owner-sha256 $ownerPin --catalogue-sha256 $cataloguePin
```

Obtain both file digests from the trusted owner. The owner JSON now requires
exactly two objects, the [original admission](ProjectionStaging.md) under
`admission` and the controller's accepted job status under `completion`.
Use the [controller custody checks](ProjectionCustody.md) for the required
pins. A list of local case folders is no longer sufficient.

Before decoding, the comparison recompiles each case in a fresh verifier
process, checks the frozen source and program, loads both saves and checks
the scalar ledger and reserved tokens. It binds the owner and archive
tokens in [one transaction](ProjectionScorePublication.md). Use a private
destination supporting hard links. Resume with identical owner bytes.
Conflicts stay held.
The comparison rechecks the clean revisions, rule, ownership and exposure
checkpoint before writing. Run during a settled capture window. Results
describe the checked snapshot only. The scalar ledger excludes exact archive
hashes. Resaved stream detection extends only to tokens in the shared store.
The command cannot establish that all training streams were indexed.

Check [projection_review](ProjectionRegression.md) for all setup and curve inputs.
Read `pair_scores` in both this report and the training comparison. Each
selected edge requires agreement across both saves of both selections.
Inspect missing and extra parents even for a match. See the [curve source
comparison](CurveSource.md) for the version 3 results and limitations.
A successful command can report holds.
Neither output publishes a reader rule or attests native acceptance.

Before version 3, the two training manifests reproduced all earlier comparison fields across
18 saves. Both support pairs matched and both curve pairs stayed held.
A disposable process replay used the four reserved design IDs with a
synthetic verification boundary, substituted recipe pins and retained
training bytes. It reproduced identical scores after restart and rejected
a changed owner digest, a pending capture marker and a training archive.
This smoke preceded blind capture and owner handoff. This smoke
does not exercise the full VerifySolid subprocess on independent cases.

A separate replay exercised the actual VerifySolid subprocess on all four
reversed training cases in batch 11352baf178e5e90. At the original [desktop
control path](../../Gotchas/Research/ProjectionStockPath.md), all four
verified digests and eight saves matched. The capture checkout had advanced
to 0ecc641fb2 from c524579d82. This demonstrates verifier compatibility
only. A scoring run requires the exact trusted owner revision.

For disclosed scores, audit [field coverage](ProjectionEvidence.md) before interpreting individual switch results.
