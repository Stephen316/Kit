# Worker ceiling recovery

Status: gate implementation; [cooperative custody and automatic recovery service](CustodyHandshake.md) staged unarmed. Native recovery and live boundary deployment remain unproven.

Task `A08-CeilingRecovery`, owner Stephen316 / implementation agent, depends on PRs #573 and #576.
The coordinating owner holds project item `claim:A08-CeilingRecovery:eaa30840`, In Progress.
Exit requires a reviewed current revision, a fix-bearing clean source, independent five/seven measurements, and automatic launcher custody.

## Recorded incident

The recorded reopen worker failed passive owned attachment after 577 missing owned ROT lookups and zero rejected calls.
The exception reported `process_exited=False`.
The lifetime recorded worker exit 1, no phase timeout, no unexpected native exit, and subsequent owned cleanup.
The schedule recorded five attached workers, zero registration timeouts, and minimum free physical memory 9,730,572,288 bytes.
These observations establish missing owned automation registration during the attachment window.
They do not explain why registration was absent.
Root cause remains **unproven**. Neither memory exhaustion nor an identity mismatch is established by these artifacts.

## Promotion API

`PromoteHost.PromoteHost` accepts a loaded `ParallelHost`, a pinned recovery receipt, and trusted launcher callbacks.
`inspect_boundary` must inspect current mutex custody, owner identity, all cohort ledgers, and native process inventory.
`free_memory` must measure current available physical bytes.
These callbacks are an internal trusted launcher contract, not an external attestation API.
The module does not acquire custody or stop a guard.
Do not invoke it from an uncoordinated polling process.

The API lifts three to five, then five to seven, with a different predecessor-bound receipt each time.
It requires replay through the pinned source's real `VerifySolid` numerical verifier.
It rejects timeouts, resource stops, retries, missing attachment identities, reused cases, and unexpected native exits.
Planned successful `owned_force_stop` cleanup remains allowed, including its documented termination exit code 1.
Every accepted owner must match the complete hashed raw lifetime and attachment marker.
The requested concurrency must appear both in schedule utilization and overlapping lifetime intervals.

Memory samples must bracket the measurement, stay within five seconds, and remain above the 1.5 GiB hard floor.
Admission retains the existing six GiB reserve and measured per-worker projection.
Five-worker evidence never authorizes seven workers.

Original fallback bytes and each transition are created exclusively in `ParallelHostTransitions` and flushed before pointer replacement.
The existing fallback file becomes the current view; its complete predecessor remains in history and the immutable archive.
A restart verifies the current recovery view against both archived records.
Interrupted publication retains its pending file and refuses automatic replay; inspect it without deleting evidence.
Old schedules ending before recovery are retained but cannot immediately replay the recovered incident.
A later startup failure still lowers the ceiling through the original fallback path.

## Receipt schema

Every evidence record contains an absolute `path` and a SHA-256 `sha256`.
`RecoveryEvidence.CheckRecovery` defines the required fields and rejects missing ones.
The receipt binds `schema_version: 1`, predecessor fallback hash, exact host record, worker count, source root and source pin.
It also binds the failed source and lifetime, fix evidence, start boundary, schedule, memory observations and memory samples.
It lists every raw lifetime with its pinned `attachment` marker, and every case's configuration and accepted report.
The fix evidence must bind the same source and failed lifetime with status `native_recovery_verified`.
This status requires independent evidence; changing the string does not establish a fix.
The trusted launcher must record actual execution provenance before producing this receipt.

## Staged boundary procedure

1. Retain the running capture and its sealed source/configuration pins.
2. Stage this gate and its dependency modules in an unused directory, with a file-hash manifest.
3. Prepare independent qualification-only P02 case rosters for five workers and seven workers.
4. Bind each roster to a fresh clean fix-bearing checkout and exact unchanged host hash.
5. Let Run12 drain; require its capture queue to be empty before a Run13 recovery boundary.
6. Acquire the documented launcher ownership mutex and the shared native oracle mutex.
7. Recheck exact guard/wrapper identities, zero open attempts across every cohort, and zero SLDWORKS processes under custody.
8. Snapshot counters, launch ownership, shared-read status, fallback history, and all sealed configuration hashes.
9. Through the approved handover path, stop only the boundary-idle guard and preserve all catalogue custody.
10. Run five-worker P02 capture using the pinned source's standard desktop lifecycle, with continuous memory sampling.
11. Hash schedules, reports, controls, raw lifetimes and attachment markers, then replay numerical acceptance.
12. If every gate passes, call `PromoteHost` while launcher custody remains held.
13. Measure seven independently only if its projected reserve is admitted; otherwise retain five.
14. Relaunch the guard immediately through the documented `Win32_Process.Create` path, including failure paths.
15. Release custody only after verifying the relaunched identity and unchanged sealed hashes.

If the boundary changes, do not stop anything. Retain staged evidence and hand capture straight back.
If a canary fails, retain its artifacts and ceiling, relaunch capture, and do not retry an unchanged failure.

The follow-up [custody handshake](CustodyHandshake.md) implements the operational service for these steps and its exact deployment and arming procedure.
No fix-bearing source is established for the missing ROT registration.
The running launcher still has no installed recovery callback.
Therefore this procedure is **not armed**, and this task has not started a canary or changed the ceiling.
The older seven-policy service terminates its guard; it must not be copied without the boundary and relaunch guarantees above.

## Verification

`CheckRecoveryPromotion.py UNUSED_DIRECTORY` exercises real filesystem denial, one-rung journal publication, restart validation and renewed fallback.
Its journal-success cases simulate the already-qualified native validator; they do not establish native acceptance.
`HostLadderTests.CheckRecovery` runs the process through the shared test suite and existing queue planner.
Full valid native receipt replay and automatic launcher handback remain unverified.
