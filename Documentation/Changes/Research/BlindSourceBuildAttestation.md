# Attest blind working-file builds

`BlindBuildAttestation.Attest` resolves the exact native build for a hash-pinned
working source from `MeasuredSource` retained evidence or explicitly pinned
ProgressCapture owner receipts. It validates source bytes, case identity, native
reopen and source provenance; conflicting builds and unknown sources are held.
Owner receipt inputs must include the independently pinned configuration, claim,
admission and report identities and the recorded owner snapshot.

`ReadAttested` resolves every target before invoking the provisional blind reader,
so the build input is no longer an unverified caller assertion. It does not
publish production rules or establish native application acceptance.

Offline verification resolved real retained and owner-report sources to native
build 34.4.1. A changed report pin and an unknown source were rejected. No native
capture was started.
