# Stage reserved projection captures

Use this offline step after [design reservation](ProjectionReservations.md).
The owner prepares a dedicated private controller outside all training scans.
Keep its Store, SolidWorksHost.json and later NativeAttempts together. Use a
fresh-process host with no desktop workers or routine owner. Provision only
`application:solidworks:catalogue` at capacity one, unavailable. Keep the
supervisor stopped for that private store through staging. Leave unrelated
controllers alone. No native launch permission is implied.

Run from the training checkout with unregistered designs. The separate
clean capture checkout needs the reviewed definitions and written entries
for the reserved IDs. Preserve its exact path and commit. Supply the trusted
owner's admission JSON and its independently obtained raw SHA-256. It must
contain the reservation `baseline`, absolute canonical paths `run` and
`capture_root`, full `capture_revision` and `host_sha256` computed with
Records.digest on the prepared host record. Only use trusted checkouts.
The command executes the capture checkout's recipe compiler and
[compile-only host preflight](ProjectionHost.md). Run it on the prepared
Windows capture host. A mode-only host record is insufficient.

```powershell
python -IB re/automation/InferenceGrid/Authoring/Independent/StageProjection.py admission.json designs.json C:/IndependentEvidence C:/PrivateRun/staged.json --admission-sha256 $admissionPin
```

Stage exactly four designs in one batch. The compiler checks the complete written
routes and qualification eligibility. Staging verifies the native source
roster, frozen design and program pins. The existing controller gets one
disabled, host-bound schema 3 capture job. The [first launch claim](ProjectionLaunch.md)
spends the only attempt, even if the vendor never starts. No decoder job enters the
queue. A restarted command with the same inputs and a fresh output path
can recover a never-attempted waiting job. The exposure store binds one
job digest per baseline before controller commit. After interruption keep
both stores and resume the identical plan. Do not clear the reservation.

The report records a disabled job and does not authorize dispatch. Only the
existing owner may proceed after checking custody, health, capacity, budget,
lifecycle and the private output boundary. Retain the controller result
and the native directories for [scoring](ProjectionScoring.md). The ordinary
authoring finish loop expects decode jobs and cannot finish this capture-only
run. Use the [controller receipt handoff](ProjectionCustody.md). Independent capture is still pending.

A temporary pinned source fixture with four private definitions and synthetic
written entries passed route and source checks. Two executions produced the
same report and one waiting job with zero attempts. A disabled claim returned
no work. A separate disposable controller verified four cases through session
serialization, with no second claim. Mutated programs, roster order, desktop
host and replacement revision were refused. The existing CheckDocumentJobs
process also passed. All hosts were synthetic. No vendor application ran.
