# Owned ROT attachment investigation

## Ownership

Task `A08-RotAttachDiagnostics` is In Progress, owned by the research diagnostic agent.
The parent owns project item `PVTI_lADOFJcHKs4BtfoKzhQSl_w`.
Delivery is [PR #578](https://github.com/TryUniCAD/Kit/pull/578), stacked on PR #577, head `b2a9593c3cdec51fc93a3a9fcf4150d47b311395`.
Dependencies: existing owned-process admission, source pins, and the launcher/oracle owner.
Exit: process evidence, current-head CI and configured approval, then separately measured successor deployment.
The live capture owner retains the oracle. Higher worker counts and CAD support are not qualified here.

## Recorded incident

Root cause: **not found**. Existing evidence proves missing owned-moniker lookup, not absence from every ROT registration.
The failed reopen started at 2026-12-10 14:02:26.814 UTC; cleanup completed at 14:04:29.759 UTC.
The worker reported 577 missing owned lookups, zero rejected COM calls, and `process_exited=False`.
The parent subsequently stopped its owned process. That cleanup is not an unexpected native exit.

The capture attempt is `18efe90307a65314-36a7454e` in Run11.
Group 7 author completed; its subsequent reopen failed before attachment.
The schedule started at 13:56:30.984 UTC and finished at 14:06:51.137 UTC.
The latter timestamp explains when the guard observed batch failure and persisted fallback.
It is not the failed launch time.

Admission was staggered: five admitted workers, at most two native instances starting, five attachments elsewhere.
A sibling reopen started at 14:02:20.826 UTC and attached after 39.755 seconds.
The previous author started at 14:02:04.185 UTC and attached after 21.915 seconds.
Across 21 attached lifetimes, parent-marker latency ranged from 12.633 to 72.998 seconds.
These markers are attachment observations, not exact vendor registration times.
Five simultaneous cold starts are not supported by this schedule.
A concurrency-dependent startup failure remains possible.

There are 114 utilization samples in elapsed interval 354 through 478 seconds.
Available physical memory ranged from 10,108,358,656 to 12,195,889,152 bytes.
Available commit ranged from 14,908,149,760 to 22,470,754,304 bytes.
System commit limit was 51,424,800,768 bytes.
There are 113 samples containing the failed process.
Its CPU usage increased from 0.8438 to 7.2656 seconds.
Its working set increased from 119,242,752 to 300,548,096 bytes.
At elapsed 476.331 seconds it was still `starting`, using 184,631,296 commit bytes and zero sampled busy cores.
Those observations do not establish physical or system commit exhaustion.
Subsecond pressure, allocation failure and other resource limits remain unproven.
`State/memory-history.json` contains session peak aggregates, not timestamped per-process startup diagnostics.
It cannot establish conditions at a specific missed lookup.
A separate first-phase sibling failed identity verification and recorded a termination access error.
That failure must not be conflated with the live reopen process's repeated missing-moniker result.

## New instrumentation

Startup or licence dialogs, desktop isolation, and a moniker-name mismatch remain unproven.
The historical failed worker directory contains only `Lifetime.json` and `Worker.log`.
No historical window inventory or ROT name inventory was retained there.
Low CPU usage alone does not diagnose a prompt.

Future retained workers write `AttachDiagnostics.jsonl` in their existing private session directories.
Rows bind PID, creation time, nonce, phase, UTC observation, expected moniker, and lookup/rejection counters.
Events are start, first miss, five-second missing observations, first obtained registration, and terminal outcome.
`registered` means the exact owned moniker returned an object.
`attached` additionally passes existing interface/PID and identity checks.
Every successful retained attach therefore has its own comparable baseline.
Start-to-observation latency is measured; internal vendor registration time is not.
Each row includes process CPU/working set/private bytes, available physical memory and available commit.

Window evidence includes owned top-level titles, classes, visibility and enabled state on the caller desktop.
Rows record caller session/station/desktop, owned process session, and owned thread desktop names.
The owned station is explicitly unavailable: the public station query addresses only the caller.
A different thread desktop or access error is useful evidence, not complete station-topology proof.
No control text, screenshot, process memory, token secrets or licence contents are collected.

ROT collection enumerates display names without binding any object.
One background STA receives a 250 ms observation budget.
An unfinished inventory prevents additional inventory threads for that attachment.
Pending, failed and truncated inventories are explicit; they never count as complete inventories.
Delayed inventories retain their own collection timestamp.
The limits are 4096 monikers, 128 windows and 256 owned thread desktops.
ROT names are limited to 8192 characters each and 524288 characters per inventory; clipping marks the inventory truncated.
If COM cleanup reports an invalid wrapper or COM release failure, `release_errors` retains the exception type and HRESULT while the observer releases the remaining objects and publishes its result.
Titles use a 1024-character buffer with an explicit possible-truncation flag.
A hung third-party moniker cannot block attachment waiting for its display name.
Existing outer worker custody still bounds worker lifetime.

The observer does not launch CAD, activate COM, send window messages, dismiss dialogs or change retry/fallback policy.
Observation/output failures retain the original attachment result and emit diagnostic failure to the worker log.
The existing three-argument attachment API remains compatible.
Only retained desktop capture enables the observer.
The active capture, sealed cohorts, live ceiling, ledger and pinned source are unchanged.

## Verification and next occurrence

`AttachDiagTests.CheckAttachDiag` compiles against installed interop without launching CAD.
A test-owned PowerShell window supplies a real title and live PID with no owned vendor moniker.
The actual attach loop fails with missing ROT lookups and retains window, memory, identity and terminal records.
A real registered test moniker verifies passive inventory collection.
An unwritable diagnostic destination preserves the original attachment failure.
Five shared process checks passed, including the four existing worker-ceiling gates.
The meaningful red run failed because the collector did not exist.
An earlier setup run needed its missing scratch parent created.
Native success, startup prompts, actual mismatches, isolation and recovery canaries were not reproduced.

Future source deployment belongs to the coordinating launcher owner at its approved natural boundary.
Do not patch pinned source or active cohorts to install diagnostics.
At recurrence, preserve failed and concurrent successful session diagnostics before cleanup retention expires.
Correlate UTC observations with `DesktopUtilization.jsonl`, `PhaseScheduling.jsonl` and exact lifetimes.
Inspect local titles and complete ROT inventories for the failed PID; compare successful registration latencies.
For pending ROT evidence, retain the log and use a separately owned bounded observer during an authorized reproduction.
For the unavailable owned station, obtain launcher station/desktop evidence or an authorized OS trace at reproduction.
An empty caller-desktop window list does not prove that no dialog exists elsewhere.
Raw titles and ROT names can contain private paths. Keep them local and redact before publication.

## Historical fingerprints

| Record            | SHA-256                                                            |
| ----------------- | ------------------------------------------------------------------ |
| Failed lifetime   | `c6c9a4c6924d8a8f276e75459d794b1f9f0b1b0df69900c1526bc52fbeadb5e6` |
| Failed worker log | `ba9df68fafefdca4e0cee8c54e04fe097863568005b7ec81c1da4d4e1e65a95c` |
| Schedule          | `e552e889b8dfff7e37543452c8135b92e78c02ec5f44b4ff473e033ef0685bc5` |

Raw CAD, private filesystem paths, vendor binaries and raw inventories are excluded from this document.
