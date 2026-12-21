# Exclude unverified files after a private capture interruption

For host-bound schema 2 SOLIDWORKS batches with one allowed attempt, the
batch worker writes `NativeAttempts/<session>/Attempt.json` before entering
native authoring. It binds the session, job and input digests, controller
fingerprint, generation and attempt. Keep the directory and original store.

For a single private job in terminal `failed` or `rejected` state, run
[the existing scorer](ProjectionScoring.md) with the pinned owner file.
Supply the terminal job status as `completion`. Retain the approved
admission, private registration, catalogue, source trees and frozen
exposure store. Supply an unused output path for each invocation.

The scorer checks the terminal receipt and attempt, the unique session
binding, the ordered batch manifest and every configured case. It reads
only the scheduled baseline paths. It excludes available file digests
and readable resolved streams in the private exposure store, then exits
with an error and writes no score. Save success remains unverified.
This path never launches or rearms a worker.

Treat every scan as provisional. An expired lease cannot attest process
exit. Keep independent validation on hold until the owner reconciles
writer lifetimes and repeats the scan. Preserve missing, malformed or
redirected evidence for review. A failed binding or missing manifest
cannot support recovery. Never infer a session from folder timestamps.

An offline replay at a90f8c6 used the batch worker and real batch preparation
with a simulated interruption in place of native authoring. The controller
expired one attempt. A changed binding and a changed manifest were refused.
Two scans retained seven archive and five stream identities. A late save
added two more identities. Reuse and rearming were refused. No application
ran and no native acceptance or exit was measured.
