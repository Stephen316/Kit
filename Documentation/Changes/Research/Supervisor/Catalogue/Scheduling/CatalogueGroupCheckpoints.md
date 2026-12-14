# SOLIDWORKS catalogue group checkpoints

Fresh-process catalogue captures with `desktop_workers` seal each completed group
as soon as its author and independent verifier have exited and the normal verifier
has checked its native evidence. The seal retains the original group manifest,
case identities, controls, owner evidence, measurements, archive hashes and outcome.
A group that has exhausted its bounded infrastructure retries retains its rejection
with the evidence for confirmed process exit. Other groups can still complete.

Use the existing catalogue resume command with the original checkout and run
directory. Keep `NativeCheckpoints` and `NativeAttempts` together. When the
controller issues another attempt for the same capture job, the worker checks
the job fingerprint, configured host, native executables and source pins. It
runs the existing native evidence verifier again on the original files and
queues only cases without a sealed outcome. It rejects changed evidence and
retains hard rejections. Accepted bundles still pass through the usual
controller publication and dependency checks.

The original attempt, files and native owner records remain in their original
directories. Checkpoints apply to new desktop captures and compatible retries
within the same saved run. Earlier captures without a seal retain the existing
retry behavior. This workflow does not change controller retry limits or
qualify archive contents as portable CAD.

In an offline Windows process probe, a worker exited after writing a group seal.
The replacement saw three sealed cases and nine pending. After an independent
worker sealed all four groups of copied, path-rebound CD7 evidence, the normal
batch entry point revalidated all 12 cases and 106 original archive byte streams.
It started no native group. Changing a transient lock among the 106 retained
sidecars still allowed those cases to resume. Changing an archive failed
revalidation.

A licensed run at source `faea42be4b610ba5ab29a4ce8a4c8df91ec04b50` used two
P01 cases with six archives each on SOLIDWORKS 34.4.1. The first independent
verifier lost its native session. Its bounded retry passed and sealed one
case at 180.951 seconds. The harness then stopped only that capture worker.
The normal controller retried the same job. The replacement revalidated and
skipped one case, launched the other group, and published two verified
bundles. Both decodes remained unresolved. The complete interruption run took
291.166 seconds including setup, the native retry, interruption and shutdown.
The [run receipt](../../../../../../re/automation/Acceptance/CatalogueGroupCheckpoints20261205/InterruptResume.json)
binds the case selection, attempts, seals and result hashes. A matched
uninterrupted timing comparison remains open.

The seal uses the phase and case receipt rosters for accepted archive bytes.
It excludes transient lock sidecars. See the [retained lock finding](../../../../../Gotchas/Research/Workers/SolidWorks/Scheduling/RetainedLockSidecars.md).

The existing catalogue crash-recovery integration suite passed eight scenarios in
10.89 seconds, including restart after a sealed terminal rejection and refusal
if its confirmed-exit evidence changes.

## Task record

Task A08c-CatalogueGroupCheckpoints is in progress. The owner is the Codex
checkpoint agent on branch codex/trial-group-checkpoints. Scope is checkpoint
publication and recovery for independently verified SOLIDWORKS desktop groups.
The task depends on [group recovery PR #475](https://github.com/TryUniCAD/Kit/pull/475)
and the existing owned fresh-process verifier. Delivery is
[PR #483](https://github.com/TryUniCAD/Kit/pull/483). Restart and integrity
evidence, current-head CI and configured approval form the exit conditions.
The [live project](https://github.com/orgs/TryUniCAD/projects/1) tracks the claim.
