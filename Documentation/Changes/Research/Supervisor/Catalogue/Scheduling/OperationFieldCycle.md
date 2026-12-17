# Operation fields after catalogue exhaustion

The [retained cycle](DefaultRetainedCycle.md) can run an operation reader
alongside whole-file replay. Its scope is the SOLIDWORKS 2026 catalogue.
It keeps qualification, native acceptance and public SDK changes separate.

## Install

Pass `--field-runner ROOT` to PrepareCycleLauncher.py in addition to the
existing runner. Use an isolated clean checkout with FieldCycle.py. Generate
from the original supported launcher. Keep the same drained installation,
backup and stop procedure. Place FieldCycle.json next to RetainedCycle.json
under local owner control. Supply absolute `reader` and existing empty
`output` paths, plus a `pins` object with the full `runner` and `reader`
commits. Use a separate output directory from whole-file replay.

Leave `crossed_capture_budget` at zero for offline work. Setting it to 1
permits one new two-direction revolve discriminator when retained baseline
angles are all in ascending order. Supply the trusted `capture_root`,
`capture_revision`, `host` file and `host_sha256`. Use a reviewed native
host with fresh process verification. The worker preserves the request
before admission and refuses automatic retries, including after process
failure. A retained successful challenge is read from the same directory.
The owner checks the exhausted snapshot, stop marker and controller
attempts before using the existing desktop scheduler. Never delete
admission history to force a repeated capture.

For direct invocation run the following from the pinned authoring directory.

~~~text
python -B FieldCycle.py GUARD/FieldCycle.json
~~~

## Evidence and limits

The controller receipt pins each archive bundle. The checkpoint must bind
the same configured case to independent measurements. Verify stock
controls and every saved hash. Read the operation twice through the
selected SDK. Use driving parameters with an owned eight-byte scalar span or a typed
length object whose value agrees with the display cache. For a rounded
angle without a scalar span, require one named scalar in the owning feature
record, one exact second copy, and agreement with the displayed precision.
Record the scalar and copy displacement. This does not distinguish an
authoritative field from a cache for writing.

For discovery extrusions the worker searches for a unique parameter that
tracks a varying operation measurement across edits. For qualification
and holdout recipes the operation hypotheses are predefined. Freeze the
observed schema variants and test the bindings on separate complete case
bundles. A crossed-angle test also requires a swapped mapping to fail.
The operation reader activates only matching fields with measured variation.
It issues research projections including source hashes and scalar provenance
for subsequent cases. A counterexample removes the affected recipe from
the active set. Unsupported scopes remain visible in Progress.json.

The output directory contains an exclusive owner database, Progress.json,
per-revision candidate plans, case receipts and Active.json. The reader
uses these data-only rules during the remaining pass. It never evaluates
generated source. It does not infer general topology, sketch constraints,
arbitrary new operation classes or full feature semantics. Production
changes still require separate evidence and review.

See [crossed-angle controls](../../../../../Gotchas/Research/Supervisor/CaptureGuard/CrossedAngleControls.md).

## Verification

The first square control was rejected before save. A new controlled
profile at 145.7944 mm height used angles of 37.125 and 103.375 degrees.
The native owner recorded separate author and reopen processes and eight
saved parts. The retained desktop host recorded forced cleanup of both
owned processes after their successful phases. Both exits were observed.
The operation comparison covered those eight files and 24 retained files.
Two separate SDK reads agreed per file. The angle projection recovered
the full values while the public display showed 37.13 and 103.38 degrees.

Run `python -B CheckFieldCycle.py GUARD/FieldCycle.json` in the authoring
directory to verify the successful challenge receipt. The real archive
control altered a single byte of the second angle copy, which prevented
recovery of the affected scalar. A swapped direction mapping also failed.
These files expose the original precision issue and serve as regression
controls for its correction. They are not unseen proof of the correction.
The remaining retained cases are checked as the research reader proceeds.

A Windows reader briefly blocked replacement of Progress.json. Bounded
retries now tolerate sharing conflicts and propagate persistent failure.
The launcher stop control completed without a native start. The live
installation uses the existing replay revision and a separate pinned
operation checkout. The single successful challenge is retained and
the live configuration has no further native capture budget.

## Applying a scoped rule

Use the trusted recipe and SOLIDWORKS build supplied by the catalogue.
The standalone research reader emits a separate JSON projection of the
owned operation fields. It is not a general part reader.

~~~text
python -B ReadOperationFields.py GUARD/FieldCycle.json ARCHIVE --recipe revolve-two-direction --build 34.4.1
~~~

For withdrawn constant fillets, supply `--repair-runner ROOT` to the launcher
generator. The pinned repair runs after the main cycle. It uses no native
budget. To investigate a withdrawal while other families are still running,
run `python -B RepairFields.py GUARD/FieldCycle.json REPAIR_COMMIT` from that
checkout. It uses an exclusive repair owner and records Result.json separately
under the epoch and repair revision. A held result cannot authorize a read.

The repair compares named radius values to display precision and intersects
the matching binary positions across edits. Freeze the first case's shared
positions. Require all of them on every subsequent file, plus independent
agreement with the reopened radius. An extra coincidental copy may disappear
after editing. Pass `--recipe fillet-constant --build 34.4.1 --repair REPAIR_COMMIT`
to ReadOperationFields.py for a successful repair. Keep the original refusal
for audit. The public SDK and original active rule set are unchanged.

The scoped fillet repair matched all 85 files across 17 retained cases.
The research reader recovered 3.7536 mm from the part displaying R3.75.
Changing one required duplicate byte caused the reader to reject the file.
The first attempt requiring identical sets of all copies stopped after
40 files. Its failure receipt remains separate.

See [supervised research](AutonomousResearch.md) for controlled follow-up
measurements, field learning, draft recovery and restart limits.
