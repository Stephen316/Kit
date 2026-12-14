# Restore capture guard supervision

## Scope and ownership

Task `B13-SW-GUARD-RESTORE-20261210` is a bounded operating child of B13.
Stephen316 owns the capture programme. The guard restore implementation sub-agent owns this intervention on `codex/guard-restore-20261210`.
Delivery: [PR #567](https://github.com/TryUniCAD/Kit/pull/567).
It depends on the existing combined deployment, the serialized licensed oracle, and unchanged Run07 process custody.
The [backlog](../../../../../Maintenance/ConversionBacklog.md#capture-guard-restoration) owns the delivery record.

The intervention restores guard supervision around live Run07 and queues the prepared Run08 circle recaptures.
Subsequent generated cohorts retain source pin `3d6f8f40a9668cae963b901f21a0d6f6f3556509`.
PR [#566](https://github.com/TryUniCAD/Kit/pull/566) retains ownership of that combined capture implementation.
This child does not qualify a CAD conversion or complete the two-week B13 pilot.

## Observed failure

Guard 16300 last published `Status.json` at `2026-12-10T07:02:57.063726+00:00`.
Its stranded candidate records `status: failed`, `PermissionError(13, 'Access is denied')`, and `2026-12-10T07:03:00.188797+00:00`.
The publisher wrote a candidate and immediately replaced the destination without a sharing-error recovery path.
The exception handler recorded failure. Its final publication could fail again and exit the process.

The programme's PowerShell check read `Status.json` at 07:03:00.
A protected destination reader reproduced the exact exception, including native error 5.
Historical kernel handle ownership was not recorded, so the specific conflicting reader is correlated rather than directly traced.
No matching Application, System, or Security process-exit event was found in the inspected interval.
The recorded old guard parent 22372 was also absent during investigation.
No termination action appeared in the inspected programme activity. Run07's existing process tree survived.

## Repair and use

The [publisher](../../../../../../re/automation/Operations/CaptureGuard/PublishStatus.py) retries only `PermissionError` for twenty attempts, with 0.1 seconds between attempts.
If the destination remains busy, it logs the failure and preserves supervision for the next publication attempt.
Other errors retain the guard's failure path. Standard error now has a durable runtime log.

The [incident restore script](../../../../../../re/automation/Operations/CaptureGuard/RestoreCombined.py) seals fresh identity-bound adoption using the existing Run04 adoption mechanism.
It verifies source pins, configuration hashes, read-only ledger states, and the complete native process ancestry before deployment.
It preserves the original Run07 launch baseline and refill counters.
It retires stale Run04 adoption and places Run08 after Run07 in the stopped guard's deployment.
The script refuses a live guard or a changed incident identity. It is an incident reconstruction, not a general restart command.

The detached launch used `Invoke-CimMethod Win32_Process Create`, hidden startup information, and `CreateFlags: 8`.
Launcher 33400 started guard interpreter 17948. The guard adopted Run07 launcher 24960, created `20261210064547.402947+000`.
Run07 interpreter 31928 and its supervisor descendants retained their original identities.
Run08 has one waiting capture batch, three waiting decodes, and zero attempts at registration.

The exact executed procedure is retained in `D:/Cg27A/RuntimeGuard/README.Combined.txt`.
See the [capture guide](../../../../../Reference/Research/SolidWorksCaptureAuthoring.md#restore-the-combined-capture-guard) before a later intervention.
Never replay stale adoption identities. A live guard continues to own its in-memory deployment.

## Verification and limits

The Windows [process smoke](../../../../../../re/automation/Operations/CaptureGuard/CheckPublication.py) reproduced the original access-denied failure.
The repaired writer remained alive while a real Windows handle blocked replacement.
It retained the old snapshot, logged publication contention, and published the final snapshot after the handle closed.

The restored live guard also survived a seven-second protected reader.
Its status advanced from `07:30:51.422662+00:00` to `07:31:03.239250+00:00` after release.
Guard 17948 and adopted Run07 launcher 24960 remained alive throughout.
Run07 reached two completed capture batches while restoration proceeded.

Runtime evidence is retained in:

- `D:/KitRuns/RepairResults/GuardRestore-sol.json`
- `D:/KitRuns/RepairResults/GuardPublicationSmoke-sol.json`
- `D:/Cg27A/RuntimeGuard/GuardRestoreLiveSmoke.json`
- `D:/Cg27A/RuntimeGuard/Run07.Adoption.json`
- `D:/Cg27A/RuntimeGuard/Restore20261210T072948Z/`

The native mutex, two-supervisor ceiling, memory and disk admission limits, and no-progress rule remain unchanged.
No capture or supervisor was terminated. No live ledger was edited directly.
Run08 completion and subsequent automatic refill execution remain future operating evidence.
Current-head remote CI and configured approval remain separate delivery requirements.
GitHub rejected the documented authorized-comment review dispatch with HTTP 422 because Actions is disabled for this repository.
The requested report and actual approval are unavailable. The unrelated legacy credit failure is not configured-review evidence.
Source review does not establish rendered documentation usability or full language-standard conformance.
