# Compare reserved projection pairs

Use the [version 2 reservation](ProjectionReservations.md) and its original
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

Obtain both file digests from the trusted owner. The owner JSON requires
the pre-capture reservation's `baseline`, the full `capture_revision` and
`cases` keyed by every reserved recipe ID. Each entry supplies an absolute
`case_directory` containing ConfiguredCase.json, its raw `configuration_sha256`
and `verified_digest`. The latter is RegistryQualification.Digest of the
fresh VerifySolid return before batch wrapping. The owner must independently
attest this roster and its admission. A locally computed hash alone cannot
authenticate the owner, launch revision or timing of the reservation.

Before decoding, the comparison recompiles each case in a fresh verifier
process, checks the frozen source and program, loads both saves and checks
the scalar ledger and reserved tokens. It binds the first verified owner
digest to the reservation. Resume with identical owner bytes. An interrupted
run may have bound that digest before reserving archives. Conflicts stay held.
The comparison rechecks the clean revisions, rule, ownership and exposure
checkpoint before writing. Run during a settled capture window. Results
describe the checked snapshot only. The scalar ledger excludes exact archive
hashes. Resaved stream detection extends only to tokens in the shared store.
The command cannot establish that all training streams were indexed.

Read `pair_scores` in both this report and the training comparison. Only
the support field can match, and only when both repeated saves of both
selections match the native parent through completed typed records.
The curve source remains held. A successful command can report holds.
Neither output publishes a reader rule or attests native acceptance.

The two training manifests reproduced all earlier comparison fields across
18 saves. Both support pairs matched and both curve pairs stayed held.
A disposable process replay used the four reserved design IDs with a
synthetic verification boundary, substituted recipe pins and retained
training bytes. It reproduced identical scores after restart and rejected
a changed owner digest, a pending capture marker and a training archive.
The actual blind capture and owner handoff remain outstanding. This smoke
does not exercise the full VerifySolid subprocess on independent cases.

A separate replay exercised the actual VerifySolid subprocess on all four
reversed training cases in batch 11352baf178e5e90. At the original [desktop
control path](../../Gotchas/Research/ProjectionStockPath.md), all four
verified digests and eight saves matched. The capture checkout had advanced
to 0ecc641fb2 from c524579d82. This demonstrates verifier compatibility
only. A scoring run requires the exact trusted owner revision.
