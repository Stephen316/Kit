# Checkpoint annotations are not canonical verifier output

## Expectation

A retained qualified report can appear identical to a fresh canonical `VerifySolid` result.

## Actual behavior

The checkpoint producer adds `desktop_checkpoint` after canonical verification.
Its fields identify a checkpoint record and whether it was recovered.
The annotation is not a new native acceptance result.
Blind canonical comparison rejects legitimate retained data.
Discarding the annotation loses its provenance.

## Workaround

Preserve the original report and validate the typed reference separately.
Bind the raw record, original producer pins, execution/source/host binding and complete group evidence.
Recompute controls and canonical outcomes with the unchanged producer inspection.
Retain immutable provenance and raw-record artifacts, and verify them on every replay.
Reject missing, changed or mismatched evidence.

The [composition entry](../../../Changes/Research/Supervisor/Catalogue/Recovery/CatalogueProgrammeRecoveryComposition.md) links positive, recovered, legacy and tamper-refusal process evidence.
No fresh native or conversion acceptance is claimed.
