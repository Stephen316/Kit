# Reuse verified Windows research artifacts

## Behavior

Windows research intake now verifies an existing content-addressed artifact before reusing it.
Repeated record intake avoids creating a new temporary file.
Repeated file intake still reads and hashes the complete bounded source, then avoids a durability flush for its disposable duplicate.
Both paths verify the stored artifact's bytes and retain corruption refusal.
New artifacts retain the existing flush, synchronization and publication sequence.
POSIX publication retains its directory synchronization sequence.

The change uses the existing controller and artifact interfaces.
No configuration or job-definition change is required.
It does not extend a lease or execution deadline, skip a decoder stage, change qualification, or retry a failed operation.

## Evidence and limits

Task `A08-DecodeDeadlinePersistence` investigates deadline stops at pinned research revision `c4978ddfe85e8b1dd61dfaa341481dee37b2cf54`.
Copied immutable receipts bind two affected eight-archive midplane extrusion bundles.
Detached uncached worker replays completed in 35.162 and 20.432 seconds under profiling.
The first isolated cached replay exceeded the 300-second execution budget before completing its first bundle.
Its sixth archive took 139.249 seconds with 1.188 seconds of CPU time.
Stack samples include artifact synchronization inside failure-occurrence publication.
These observations reproduce persistence overhead; they do not prove the historical live processes stopped at that boundary.

The [evidence record](../../../../re/automation/Acceptance/DecodeDeadline/ArtifactReuseEvidence.json) distinguishes source proof, reproduction and correlation.
The [gotcha](../../../Gotchas/Research/Controller/DuplicateArtifactsStillFlush.md) explains the durability boundary.
The controller process regression checks repeated intake, immutable target bytes and corruption refusal through real CLI processes.
Two controller process checks passed on Windows with Python 3.14.6 in 6.32 seconds.
The existing public research CLI replay retained identical reports and byte-identical document artifacts on all 24 archives: sixteen affected inputs and eight held-out inputs.
Both CLI runs correctly returned exit 2 with all 24 archives unresolved.
On the same private store, three duplicate record writes took 7.549–22.934 seconds before the change and 0.001238–0.001259 seconds after it.
Duplicate bundle writes took 0.156–2.066 seconds before and 0.004417–0.004585 seconds after.
Instrumentation counted one actual synchronization per baseline call and zero per changed duplicate call.
Timing varies with host activity; avoided synchronization and identical bytes are the bounded verified result.
Across the sixteen affected archives, measured cold-cache decode calls totaled 718.755 seconds before and 300.273 seconds after the change.
Warm-cache decode calls totaled 126.314 seconds before and 15.175 seconds after.
These totals exclude cache construction and the final source check and do not establish complete supervised job durations.
The two cases used separate before/after stores; concurrent host activity was not controlled.
The existing shard planner and completeness report verified the two selected controller process cases with no reused results.
Current-head hosted CI, configured approval, merge-group acceptance and production CAD acceptance remain separate gates.

The cache and source-preparation implementation belongs to PR #554.
PR #561 owns SQLite contention recovery.
PRs #557, #559 and #560 retain their runtime-preflight, startup-observability and property-reader scopes.
This delivery changes only the shared artifact-store implementation on current main.
