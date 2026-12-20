# Research session supervisor

## Qualified field publication

Configure [field reads](../../Changes/Research/Supervisor/Catalogue/Scheduling/QualifiedFieldPublication.md)
to project registered fields from a pinned part after independent verification.
Check each worker separately for held evidence.

## Purpose

A08a adds a local supervisor under `re/automation/`.
It claims jobs for named pools, runs each attempt in a private session directory and finishes the job through a controller adapter.
Use this page to configure the supervisor, register runners and read its receipts.
The [parallel-session design](ParallelSessions.md) explains the full architecture.
The [step register](AutomationSteps.md) records the status of A08a and the later A08b and A08c steps.

The supervisor does not decode CAD files, launch CAD applications or call models.
Registered runner programs do that work.
Production conversion must not import this research code.

Lease renewal timing appears in the supervisor event output. Retain `STATE/lease-watch.jsonl` for passive samples of delayed passes. See [passive lease timing](../../Changes/Research/Supervisor/Runtime/PassiveLeaseTiming.md) for record fields, retention and diagnostic limits.

## Before you start

You need Python 3.11 or later on Linux or macOS.
Windows requires Windows 10 or newer, Python 3.14 and the existing locked `pywin32` development extra.
The installed `kit research --root CHECKOUT supervisor ...` command supports this Windows path.
Its launcher forwards handled console cancellation to the supervisor and waits for worker cleanup.
Use a shared Windows console for this cancellation path. Forced launcher termination still requires lease and recovery controls.
The Windows path uses private Job Objects, restricted handle inheritance and process creation-time fencing.
An owned built-in A03 supervisor reuses one bounded Windows helper for single-job claims. [Warm Windows claim helper](../../Changes/Research/Supervisor/WindowsWarmClaim.md)
Linux and macOS retain their process-group and `wait4` paths.
The hosted Linux research fixture observes a bounded cgroup OOM through the normal supervisor settlement path. [Hosted Linux supervisor witness](../../Changes/Research/Supervisor/HostedSupervisorOom.md)
See [Windows supervision](../../Changes/Research/Supervisor/WindowsResearchSupervisor.md) for the exact process contract and verification limits.
Actual application authoring workers remain A08c work.
Initialize an [A03 controller store](ResearchController.md#commands), or supply another adapter.
Choose a private state directory on a local disk.

## Configuration

The configuration is one JSON object.
Relative paths resolve against the directory of the configuration file.
This example uses example paths:

```json
{
  "state": "/var/tmp/KitSupervisor",
  "controller": { "adapter": "a03", "store": "/var/tmp/KitResearchState" },
  "registry": "Runners.json",
  "worker": "supervisor:workstation",
  "pools": { "decode": { "max_sessions": 4 } },
  "resources": { "provider:fixture": 2 },
  "stop_grace_seconds": 10,
  "poll_seconds": 0.2
}
```

| Field                 | Required | Meaning                                                                              |
| --------------------- | -------- | ------------------------------------------------------------------------------------ |
| `state`               | Yes      | Private state directory with the lock, sessions, claims and pause file               |
| `controller`          | Yes      | `{"adapter": "a03", "store": ...}`, or `module`, `class` and `options`               |
| `registry`            | Yes      | Runner registry file                                                                 |
| `pools`               | Yes      | Each pool's `max_sessions`, 1–64; must match the pools in the registry               |
| `worker`              | No       | Worker label recorded on each claim; default `supervisor:local`                      |
| `resources`           | No       | Counted controller resources and their capacity, 1–64, set at each start             |
| `stop_grace_seconds`  | No       | Time between `SIGTERM` and `SIGKILL`, 0.1–60 seconds; default 10                     |
| `poll_seconds`        | No       | Time between supervision passes, 0.05–5 seconds; default 0.2                         |
| `reserved_cpus`       | No       | Logical CPUs kept outside the session budget, 0–65,536; default 2                    |
| `reserved_memory_mib` | No       | Available memory kept outside the session budget, 0–1,048,576 MiB; default 4,096 MiB |
| `max_log_bytes`       | No       | Retained bytes per output stream, 1 KiB–64 MiB; default 1 MiB                        |

The supervisor sets only the capacity of a configured resource.
Mark a resource available with the controller command after you verify it.

## Recorded claim occupancy

For an existing capacity-one A03 resource, use a past Unix-time window to inspect which portion of it had a controller claim.

```sh
python3 re/automation/Supervisor.py --config /absolute/path/Supervisor.json \
  status --claim-occupancy application:fusion:local 1730000000 1730003600
```

The report labels its scope as A03 claim occupancy. The union of recorded claim intervals is clipped to the requested window. Closed claims use their immutable attempt receipt and original resource declaration. A current open claim contributes through the requested end of the window. Readback gives the observed resource availability and the number of intersecting closed and open claims. The ordinary status command keeps its existing response.

A controller claim includes worker setup, waiting and settlement while the resource is held. The application busy-time target requires separate native measurements.

## Runner registry

The registry maps each job kind to one runner.

```json
{
  "runners": {
    "decode.fixture": {
      "pool": "decode",
      "argv": ["python3", "re/automation/runners/Example.py", "{session}"],
      "result_schema": "re/automation/schemas/Example.json",
      "threads": 1,
      "initial_peak_memory_mib": 2048
    }
  }
}
```

The runner and schema paths in this example are placeholders.
The repository does not ship a registry, because no production runner exists yet.

| Field                      | Required | Meaning                                                                                                                                                                                                                                                          |
| -------------------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `pool`                     | Yes      | Pool that runs this job kind                                                                                                                                                                                                                                     |
| `argv`                     | Yes      | 1–64 arguments; a whole `{session}` argument is the only substitution                                                                                                                                                                                            |
| `result_schema`            | Yes      | JSON Schema for the `records` value; relative paths resolve from the root                                                                                                                                                                                        |
| `threads`                  | No       | Threads per session, 1–256; recorded for A08b capacity limits                                                                                                                                                                                                    |
| `max_memory_mib`           | No       | Sampled group-memory stop threshold, 1–1,048,576 MiB; default twice the initial estimate, capped at the maximum                                                                                                                                                  |
| `initial_peak_memory_mib`  | No       | First memory estimate, 1–1,048,576 MiB; recorded for A08b capacity limits                                                                                                                                                                                        |
| `application_installation` | No       | Owner-controlled application installation for [acknowledging accepted output](../../Changes/Research/Workers/SupervisedApplicationAcceptance.md). Relative paths resolve from the registry directory. Requires the built-in A03 adapter and a single-job runner. |

The schema checker accepts `type`, `properties`, `required`, `additionalProperties`, `items`, `enum`, `const`, `minLength`, `maxLength`, `minimum`, `maximum`, `minItems` and `maxItems`.
It refuses a schema that uses any other keyword.
The registry rejects `model.*` runner declarations while A10 execution is disabled.
An A03 job of that kind can remain queued while a supervisor with a deterministic registry runs its configured pools. Model execution requires separate A10 authorization.
An application runner's configured installation must match the installation it uses for dispatch.
Keep the installation file in a private directory controlled by the supervisor owner.
Preserve the supervisor state directory and original installation bytes for [acknowledgement recovery](../../Changes/Research/Workers/ApplicationAckRecovery.md) across process restart.

## Optional grouped sessions

A runner may opt into [group protocol 1](../../Changes/Research/Supervisor/GroupedSmallFileSessions.md) with `group_protocol: 1` and an explicit `group_peak_memory_mib` floor.
It must also support the existing single-job contract.
Groups contain 2–20 members with the same kind, tool version and rule version.
The combined input footprint must be below `group_limit_bytes`, which defaults to 1 MiB.
Set `group_max_members` from 2 to 20 to lower the member ceiling. The default is 20.
Fresh catalogue runs use groups of up to eight rescans and a strict 16 MiB combined footprint limit.
Resumed runs use their saved runner settings. [Catalogue rescan throughput](../../Changes/Research/Supervisor/Catalogue/CatalogueRescanThroughput.md)
The supervisor retains single-job fallback when a job cannot group or the group estimate cannot fit.

A grouped worker receives `group.json` with `group_session_version: 1` and ordered member paths such as `jobs/00/job.json`.
Each member has its own inputs, private `work/` directory and `result.json`.
Tokens remain outside the worker manifests.
A03 renews all member leases in one controller invocation and renews remaining members during bounded output intake.
Group staging renews when due and the launch gate checks every member again after durable process publication.
The controller counts every logical job and resource while CPU and memory count one physical process tree.
The total declared output limit is 256 MiB for the group.

Failed or invalid members retry singly using durable generation/fingerprint markers.
Restart recovery preserves this decision.
At least one current member must settle before the group can affect adaptive capacity. [Group settlement and adaptive capacity](../../Changes/Research/Supervisor/GroupedAdaptiveSettlement.md)
Group memory histories are separate by actual member count, and single-job observations cannot reduce the explicit group memory floor.
See [the accounting gotcha](../../Gotchas/Research/Supervisor/GroupedLeaseAndMemoryAccounting.md) before setting group limits.
Calibration and native application acceptance remain separate steps.

## Session contract

The supervisor starts each runner without a shell, in a new process group, with the repository root as its working directory.
The environment contains only `PATH`, the locale variables, `TZ`, `KIT_SESSION`, and `HOME` and `TMPDIR` set to `work/`.

On POSIX, an isolated bootstrap waits for the supervisor to write and sync process recovery metadata before it executes the configured worker.
The parent releases it through a private pipe; parent death before release exits the bootstrap without running the worker.
See [the launch-gate contract](../../Changes/Research/Supervisor/PosixWorkerLaunchGate.md) for identity, timeout and verification limits.

The built-in Windows A03 adapter stages inputs through a read-only store lookup bound to the current supervisor owner. The existing content checks apply before and during the private copy. [Windows artifact staging](../../Changes/Research/Supervisor/WindowsArtifactStaging.md)

| Path           | Writer     | Content                                                                |
| -------------- | ---------- | ---------------------------------------------------------------------- |
| `job.json`     | Supervisor | Job definition, attempt, generation, fingerprint, inputs and `stop_at` |
| `inputs/`      | Supervisor | Copies of the bound input artifacts, named by SHA-256 and verified     |
| `work/`        | Runner     | Temporary files                                                        |
| `result.json`  | Runner     | `outcome`, `reason` and `records`                                      |
| `stdout.log`   | Supervisor | Standard output of the runner                                          |
| `stderr.log`   | Supervisor | Standard error of the runner                                           |
| `session.json` | Supervisor | Process identifier and process start time for restart fencing          |
| `receipt.json` | Supervisor | Exit status, signal, stop reason, duration and peak memory             |
| `finish.json`  | Supervisor | The receipt, the validated result, the error and the `stderr` tail     |

`job.json` never contains the lease token.
Claim files stay in the private `claims/` directory, which runners do not receive.
The runner selects `completed`, `rejected`, `waiting_evidence`, `waiting_ci` or `waiting_application`.

| Runner end                   | Controller outcome | Reason                                   |
| ---------------------------- | ------------------ | ---------------------------------------- |
| Exit `0` with a valid result | Runner's outcome   | Runner's reason                          |
| Exit `0` with a bad result   | `retry`            | `invalid result: ...`                    |
| Exit status other than `0`   | `retry`            | `runner exited with status N`            |
| Signal                       | `retry`            | `runner ended by signal N`               |
| Stopped by the supervisor    | `retry`            | `session stopped: deadline`, for example |
| Stale lease                  | No finish          | The controller has already requeued it   |

A completed runner may include an optional `artifacts` map from role to relative `work` path, SHA-256 and byte count.
The A03 adapter accepts up to 64 regular files and 256 MiB in aggregate before session cleanup.
It rejects traversal, symbolic links, reparse points, hardlinks, duplicate file identities and mismatched bytes.
Accepted results replace private paths with durable digest/size references.
The existing controller `artifact` operation retrieves those bytes; status and dependency checks verify them.
Custom adapters must declare `OutputArtifactsVersion = 1`; otherwise only the existing metadata result protocol is accepted.
See [durable worker outputs](../../Changes/Research/Workers/DurableWorkerOutputs.md) for the wire format, lease fences and remaining verification limits.

The [local application dispatcher](../../Changes/Research/Workers/LocalApplicationDispatch.md) submits pinned Fusion phases to an owner-controlled add-in queue.
Its fresh main-thread control probe, restart handoff and private spool protocol remain separate from native qualification.
Windows ordinary Phase A requires an explicit owner opt-in and a pre-provisioned private endpoint. The hosted case checks the open-document refusal through the real queue. Licensed Windows capture and restart evidence are still pending. [Windows Fusion configuration and limits](../../Changes/Research/Workers/WindowsFusionPhaseA.md)
Automatic restart and downstream input binding remain open.

`finish.json` becomes the controller result for every finished attempt.
After the controller accepts it, the supervisor removes the session directory and the claim file.

POSIX startup now blocks the configured worker until `session.json` and its directory are synced and current leases pass renewal.
A private pipe makes an unreleased bootstrap exit if the supervisor dies; the process identity remains stable across worker execution.
See the [launch gate change](../../Changes/Research/Supervisor/PosixWorkerLaunchGate.md) for the 30-second bootstrap bound and pending process evidence.

Each output stream retains its first `max_log_bytes` bytes.
The supervisor continues draining additional output so a full log does not block the runner.
Receipts record each stream's limit, observed bytes, retained bytes and dropped bytes.
These counters measure drained output, not bytes a killed process never wrote.
See [bounded session logs](../../Changes/Research/Supervisor/BoundedSessionLogs.md).

## Resource admission and memory stops

The supervisor checks CPU and memory headroom before claiming a job.
Running sessions reserve their configured threads across all pools.
New and growing sessions reserve memory beyond the last host measurement.
The largest registered runner estimate and any higher learned estimate determine admission for each pool.
Running sessions use the estimate for their exact job kind and tool version.
Use separate pools for runners with materially different estimates.
Denied jobs stay queued without consuming a lease or attempt.
An `admission` event records changes to a pool's blocking reason.

Linux uses `MemAvailable` and available CPU affinity.
macOS uses free pages plus the larger of inactive or purgeable pages from `vm_stat`.
Windows uses available physical memory from `GlobalMemoryStatusEx` and the supervisor's process affinity mask.
These measurements do not enforce container quotas.
Each supervision pass samples resident memory for the whole process group.
An exceeded `max_memory_mib` stops that group with reason `memory_limit` through the existing retry protocol.
Receipts retain `sampled_group_peak_memory_bytes` and `memory_limit_bytes`.
This sampled threshold is not an operating-system allocation limit.
A missing required measurement stops active sessions and exits after cleanup.
See [resource headroom](../../Changes/Research/Supervisor/ResearchResourceHeadroom.md) for bounds and remaining limits.

## Capture guard host admission

The optional capture guard host policy selects seven, five, or three workers from measured native group memory.
Seven workers require an `expanded` host record and a verified memory budget.
Startup failures follow the recorded 7-to-5-to-3-to-incident-one ladder.
Memory selection cannot promote a recorded failure ceiling.

The budget uses the largest measured concurrent group peak per instance with a 25 percent margin.
Admission requires the projected free memory to remain at least 6 GiB.
The guard selects a host before sealing a new cohort and checks live memory again before launch.
Sealed cohorts retain their host bytes.
A memory wait exceeding ten minutes becomes a recorded repair incident.
Operator capture pauses prevent successor preparation and launch.

The existing desktop scheduler retains its own physical-memory, commit, CPU, and startup checks.
Its 2 GiB reserve does not establish the guard's 6 GiB target.
Native commit settings and existing hard-stop controls remain unchanged.
See [seven-worker admission](../../Changes/Research/Operations/SevenWorkerAdmission.md) for configuration, verification, and limits.

New successor cohorts can use the separate
[passing-selection patch](../../../re/automation/Operations/CaptureGuard/SuccessorSelection.md).
It requires three distinct accepted cases and zero rejections on the generation source pin.
Thin and cut revolve remain held for separate fix-canary promotion.
The patch preserves sealed cohorts and the global startup-failure ceiling.
It does not provide active-cohort supersession or an automatic deployment service.
See the [change entry](../../Changes/Research/Operations/PassingSuccessorSelection.md) for measured limits.

## Versioned memory learning

Accepted completions with a positive sampled process-group peak enter private `state/memory-history.json`.
The history keeps the last 50 observations per job kind and `tool_version`, with at most 128 recently updated groups.
Before five observations the registry estimate applies; afterward the nearest-rank 95th percentile receives a 25 percent margin, rounded up to a byte.
A new tool version starts with its registry estimate.
Retried, rejected, stale and unmeasured sessions contribute no sample.
An accepted, verified Linux kernel OOM doubles the applicable reservation estimate and stores it as a separate minimum. [Kernel OOM memory estimate](../../Changes/Research/Supervisor/KernelOomMemoryEstimate.md)

The controller exposes the next job's version only after a claim.
Pre-claim admission therefore keeps the registry estimate and any higher learned version estimate.
It never uses an older version's smaller footprint to admit an unknown version.
Invalid stored history blocks claims; a history write failure preserves the prior cache and disables learning until restart while leaving the accepted job complete.
See [versioned memory estimates](../../Changes/Research/Supervisor/VersionedMemoryEstimates.md) and [the version boundary](../../Gotchas/Research/Supervisor/PreclaimVersionsAreUnknown.md).
Adaptive concurrency is enabled by default through the strict boolean `adaptive_limits` field.
Each pool starts at half its calculated capacity, with a minimum of one when capacity exists.
After the first actual start, healthy increases are bounded to one slot per 60 seconds and require measured load, available memory and applicable Linux PSI guards.
Missing metrics block upward increases explicitly.
Windows uses the observed CPU busy fraction over a 60- to 70-second interval.
The interval requires unrestricted affinity on a host with one Windows processor group.
At or above 85 percent busy time, the pool holds its current target.
Admission events report the measurement as `host.cpu_busy_fraction_1m`.
[Windows adaptive CPU measurement](../../Changes/Research/Supervisor/Adaptive/WindowsAdaptiveCpu.md)
Memory-limit stops, independently matched Linux memory-cgroup OOM receipts, two deadline stops within 600 seconds and below-reserve memory episodes reduce the target conservatively. [Hosted Linux OOM evidence](../../Changes/Research/Supervisor/HostedSupervisorOom.md)
Existing sessions drain normally when the target falls.
Set `adaptive_limits` to `false` to use the measured capacity directly.
See [adaptive pool limits](../../Changes/Research/Supervisor/AdaptivePoolLimits.md) for evidence events and branch limits.
The deadline-pair event records both physical session IDs and the elapsed time between their accepted stop observations. [Deadline backoff evidence](../../Changes/Research/Supervisor/AdaptiveDeadlineEvidence.md)
The matched Windows offline sweep sustained sixteen decoders for 5.681 seconds and completed all applicable comparisons. Every measured throughput gain exceeded the recommendation threshold. [Offline calibration](OfflineCalibration.md) [Matched Windows sweep](../../Changes/Research/Supervisor/SixteenWorkerCalibration.md#windows-sweep-with-the-warm-claim-helper) [Grouped session evidence](../../Changes/Research/Supervisor/GroupedSmallFileSessions.md)

## Stops, pauses and stale leases

The supervisor renews each lease at one third of `lease_seconds`.
It stops a session at the execution deadline minus the smaller of `stop_grace_seconds` + 2 and half of `timeout_seconds`.
That margin lets the job finish before the controller deadline.
A stop sends `SIGTERM` to the process group, then `SIGKILL` after the grace period.

A renewal that returns a stale lease stops the session at once and does not finish the job.
The A03 controller reports a stale lease with exit status `3`.

Pause a pool with `pause <pool> --reason <text>`.
The supervisor stops that pool's sessions, finishes them with `retry` and claims no new jobs for the pool.
A stopped attempt counts against the job's attempt budget.
Use `resume <pool>` to remove the pause.

## Restart fencing

The supervisor takes an exclusive lock on `state/supervisor.lock` and on the adapter's lock path.
For A03 that path is `supervisor.lock` in the store.
A second supervisor exits with status `4` and a `supervisor busy` message.

At startup, the supervisor reads each remaining session directory.
It stops the recorded process group only when the process identifier and the process start time both match.
On Linux the start time comes from `/proc/<pid>/stat`; on macOS it comes from `ps -o lstart=`.
Windows records the creation time before resuming the initial thread and retains the private Job Object name.
It checks both creation time and job membership before stopping a live recorded process.
Closing the last supervisor Job Object handle terminates contained descendants after a supervisor crash.
It writes an orphan receipt and finishes the job with `retry` if the claim file is still present.
A stale lease is accepted, because the controller has already expired or replaced that attempt.

## Commands

Replace `Supervisor.json` with your configuration file.

```shell
python3 re/automation/Supervisor.py --config Supervisor.json run --idle-seconds 30
python3 re/automation/Supervisor.py --config Supervisor.json status
python3 re/automation/Supervisor.py --config Supervisor.json pause decode --reason "operator hold"
python3 re/automation/Supervisor.py --config Supervisor.json resume decode
python3 re/automation/Supervisor.py --config Supervisor.json submit Batch.json
python3 re/automation/Supervisor.py --config Supervisor.json bind evidence:example Example.bin
python3 re/automation/Supervisor.py --config Supervisor.json jobs --job example
```

`run` prints one JSON event per line and a final `summary`.
`status` shows the live owner's last eligible local admission decision for each pool in `capacity`. [Capacity status and freshness](../../Changes/Research/Supervisor/LiveSupervisorCapacity.md)
When a current A03 sample is available, `capacity.decision.controller_capacity` also reports the shared running-job maximum, running and available logical jobs, and the pool's physical session count and controller-adjusted limits.
The sample is at most five seconds old. An unverified owner, a pending reconciliation, or an expired lease or execution deadline makes the sample unavailable.
Each grouped job uses a logical slot. One group uses a single physical session, and more than one pool can observe the same free logical slots. [A03 controller capacity](../../Changes/Research/Supervisor/ControllerCapacitySnapshot.md)
An observed A03 claim refusal for its logical concurrency limit appears in the pool decision. [Controller refusal evidence](../../Changes/Research/Supervisor/ControllerCapacityRefusal.md)
Without `--idle-seconds` or `--max-seconds`, it runs until it receives `SIGTERM` or `SIGINT`.
Processing a completed application acknowledgement or rearm resets the idle interval. Controller retry backoff continues to govern when the next claim is eligible. [SOLIDWORKS timeout rearm](../../Changes/Research/Workers/SolidWorks/TimeoutRearm.md)
At shutdown it stops its sessions and finishes them with `retry`.
`submit`, `bind` and `jobs` go through the configured adapter, so they work with any adapter.

## Controller adapters

The supervisor calls only these adapter operations: `LockPath`, `DefinePool`, `DefineResource`, `SubmitJobs`, `BindInput`, `ClaimJob`, `RenewLease`, `FinishJob`, `FetchInput` and `ReadStatus`.
`RenewLease` and `FinishJob` return `{"stale": true}` for a stale lease instead of raising an error.
`ClaimJob` writes the lease to the claim file and returns the claim without its token.
The `a03` adapter calls the [controller commands](ResearchController.md#commands) as argument lists.
After installing its owner, the adapter resolves artifacts through a read-only store transaction.
It verifies the owner and copies each artifact to the private session under its input digest.
See [decoder performance](../../Changes/Research/Supervisor/DeterministicDecoderPerformance.md#stage-inputs-and-read-fusion-files).
Another adapter is a Python class loaded from `module` and `class`, with `options` passed to its constructor.
Load only an adapter module that you trust, because the supervisor executes it.

## Limits

These limits are intentional for A08a:

- A08b adds adaptive pool limits, optional grouped sessions and [standalone offline calibration](OfflineCalibration.md). Their tested checkpoints and remaining qualification belong in the [step register](AutomationSteps.md).
- Output files are bounded. Memory stops use sampled process-group RSS and cannot contain children that leave the group.
- Restart cleanup checks surviving process-group members after leader termination. Failed cleanup prevents releasing the job.
- An expired A03 attempt still marks its resources unavailable, also for counted provider resources.
- Application workers belong to A08c, and model runners belong to A10.
- Windows uses Job Objects for descendant cleanup. Its receipt records a Windows exit code and no POSIX signal number.

## If the task fails

| Symptom                                   | Action                                                                       |
| ----------------------------------------- | ---------------------------------------------------------------------------- |
| Exit status `4`, `supervisor busy`        | Stop the other supervisor for this state directory or store                  |
| `registry and configuration pools differ` | Make the `pools` keys match the registry pools                               |
| `pool has no registered job kinds`        | Start `run` once, or define the pool with the controller `pool` command      |
| A job stays `queued`                      | Check that a registry pool includes its kind and that the pool is not paused |
| Repeated `renew_error` events             | Check the controller store; the lease expires if renewals keep failing       |

## Related information

- [Parallel research sessions](ParallelSessions.md)
- [Durable research controller](ResearchController.md)
- [Step register](AutomationSteps.md)

## SOLIDWORKS retained comparisons

For the completion supervisor, enable `registry` and `retained_replay`
together. Follow the [checkpoint and restart procedure](../../Changes/Research/Supervisor/Catalogue/Scheduling/SupervisedRegistryReplay.md)
to inspect interrupted runs. Keep independent qualification separate from
the replay of previously observed samples.

## Independent native qualification

Use the [cohort configuration and recovery procedure](../../Changes/Research/Supervisor/Catalogue/Scheduling/IndependentCohort.md)
for bounded fresh evidence after ordinary capture has drained. Keep the same
exposure database across runs. Check each rule in Validation.json before use.

For bounded start-offset comparisons, pass the separate SDK pin described in
[typed offset registry comparison](../../Changes/Research/Readers/SolidWorks/FeatureOwnership/TypedOffsetRegistryComparison.md).
Use `--typed-offset-only` for that projection's verification. Its receipts explicitly record the restricted scope.
The normal replay keeps existing projections on their original reader.

## Typed offset replay

Use the [separate SDK configuration](../../Changes/Research/Supervisor/Catalogue/Scheduling/SupervisedTypedReplay.md)
to compare the typed start offset alongside the retained registry.
The supervisor requires both reader identity and revision.

## Mixed assembly and part reads

Use [mixed research supervision](../../Changes/Research/Supervisor/Catalogue/Scheduling/MixedAssemblyReads.md)
for independent offline assembly reads alongside qualified part fields.
A settled queue may include missing dependencies and unresolved data.

## Pinned part discovery

Use [paired part reads](../../Changes/Research/Supervisor/Catalogue/Scheduling/PinnedPartDiscovery.md)
to read the native part manifest and compare standalone documents with
the components of verified research assemblies. Preserve both receipts.

[Part session recovery](../../Changes/Research/Supervisor/Catalogue/Checkpoints/PartSessionRecovery.md)
continues untouched sources after an offline worker exit when the durable
roster advanced. Check the held rows in Parts.json and the exit boundary
in Parts.log. Preserve the output directory and Attempts.json on resume.

## Automatic field selection

Omit the slot in a pinned field request to use
[automatic selection](../../Changes/Research/Supervisor/Catalogue/Integration/AutomaticFieldSelection.md).
A file with no unique eligible match stays held. Other requests continue.

For a retained input, [measured field supervision](../../Changes/Research/Supervisor/Catalogue/Integration/MeasuredFieldSupervision.md)
also permits omitting the application build. The receipt must bind the
source hash to native capture evidence. Preserve the original output
and ledger when investigating a refusal.

## Assembly dependency coverage

Inspect [assembly dependency coverage](../../Changes/Research/Supervisor/Catalogue/Integration/AssemblyCoverage.md)
alongside component checks. The latter compare published part links only.
Dependencies.json includes missing references and held assemblies.

[Held assembly component recovery](../../Changes/Research/Supervisor/Catalogue/Integration/HeldComponents.md)
records paired standalone documents and owner-local placements separately
from fully linked assembly outputs.

[Root mate recovery](../../Changes/Research/Supervisor/Catalogue/Integration/RootMates.md)
compares published constraints and exposes held local mates with per-entity
occurrence evidence in Dependencies.json.

[Historical mate ownership](../../Changes/Research/Supervisor/Catalogue/Integration/VisualOwners.md)
adds visual state evidence for renamed root occurrences without replacing
direct instance paths or releasing missing sources.

[Anonymous mate placements](../../Changes/Research/Supervisor/Catalogue/Integration/MatePlacements.md)
records duplicated endpoint transforms and paired ownership separately from
native component paths.

[Run a pinned document job](../../Changes/Research/Supervisor/Catalogue/Integration/DecodeJob.md)
to discover assembly dependencies, read the selected corpus in paired sessions
and collect document and receipt paths with per-source holds in Documents.json.

[Spatial sketch points](../../Changes/Research/Supervisor/Catalogue/Integration/SpatialPoints.md)
adds paired part coordinates and matching native reference locations to the
document index without qualifying the source sketches.
## Independently checked field reads

Use [qualified field reads](../../Changes/Research/Supervisor/Catalogue/Scheduling/QualifiedFieldReads.md)
with the frozen evidence ledger. A held or withdrawn slot cannot publish
fields through this entry point.

For a standalone read without a known recipe, use
[automatic rule selection](../../Changes/Research/Supervisor/Catalogue/Integration/SelectQualifiedRule.md).
Keep the exposure store. For frozen training archives the reader can
[resolve the native build](../../Changes/Research/Supervisor/Catalogue/Integration/MeasuredSourceBuild.md)
and compare projected values against the original reopened observations.

## Frozen field coverage

Use the [field roster command](../../Changes/Research/Supervisor/Catalogue/Integration/FieldRoster.md)
to select retained sources, supervise automatic rule and build selection, and
reconcile each receipt with native measurements. Inspect both held requests
and unqualified rules before interpreting the result.

After the default supervised run, use [paired field replay](../../Changes/Research/Supervisor/Catalogue/Integration/PairedFieldBatch.md)
to check every retained training save against the same independently validated
rules. Preserve the original coverage hash and field receipts together.

For held rules with no independent cases, [prepare disjoint challenges](../../Changes/Research/Supervisor/Catalogue/Integration/DisjointChallenges.md)
to check native variation and replay proposed inputs offline. A successful
plan leaves capture holds, exposure and budgets unchanged.

Use [conditional cut replay](../../Changes/Research/Supervisor/Catalogue/Integration/ConditionalCut.md)
for P04 bundles with both blind and through-all terminations. The research
comparison keeps the original registry admission unchanged.

Use [automatic conditional P04 controls](../../Changes/Research/Supervisor/Catalogue/Integration/AutomaticConditionalCutControls.md)
to prepare disjoint controls when the held rule matches the retained conditional evidence.

## Discovery and control exposure

[Combined workflow and evidence](../../Changes/Research/Workers/SolidWorks/Documents/UnifiedDiscoveryValidation.md)
covers the discovery, qualification and document routes. Use a version 2
freeze for independent checks. Preserve all prior reservations. Older field
receipts cannot substitute for qualification on the new baseline.

Assembly demonstrator jobs require fresh component configuration, rotation and scale measurements. Earlier position-only receipts fail closed. See [component parity](../../Changes/Research/Workers/SolidWorks/Documents/AssemblyComponentParity.md).

Use [the SOLIDWORKS launcher and automatic field expansion](../../Changes/Research/Workers/SolidWorks/Documents/UnattendedFields.md)
for full pinned corpus jobs and paired retained replay after qualification.
Pass local paths for [working-file intake](../../Changes/Research/Workers/SolidWorks/Documents/WorkingSolidWorks.md).
Configure [working field learning](../../Changes/Research/Workers/SolidWorks/Documents/WorkingFieldLearning.md) for controlled part inference.
See [independent working save replay](../../Changes/Research/Workers/SolidWorks/Documents/IndependentWorkingReplay.md) for validation-only archive handling.
See [working angle inference and offline experiment routing](../../Changes/Research/Workers/SolidWorks/Documents/WorkingAngleInference.md).
The learner also [replays pinned native experiments](../../Changes/Research/Workers/SolidWorks/Documents/WorkingExperimentReplay.md) before returning a projection.
See [working challenge generation](../../Changes/Research/Workers/SolidWorks/Documents/WorkingChallenges.md) for executable controls and guard status.

See [working fillet radius learning](../../Changes/Research/Workers/SolidWorks/Documents/WorkingRadiusInference.md) for the optional two-case native capture owner.

[Structural fillet replay](../../Changes/Research/Workers/SolidWorks/Documents/StructuralFilletReplay.md) records unverified readings for additional owners.

[Native fillet comparisons](../../Changes/Research/Workers/SolidWorks/Documents/NativeFilletComparison.md) bind working predictions to a separate pinned capture.

## Capture guard startup recovery

For the December discovery guard, use the [scoped activation and restore procedure](../../Changes/Research/Operations/KnownRecoveryDefault.md).

The proposed future-observation policy can classify a single successful startup retry without lowering its ceiling.
It records native identities and lifetime hashes, and retains fallback for unsuccessful retries and repeated exits within 600 seconds.
Historical signature-based reclassification remains separate.
The [capture profile procedure](../../../re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md) prepares reversible Marketplace startup changes for a dedicated account.
The current shared interactive account requires migration before that profile change can apply.
Historical reclassification preserves original bytes and recomputes the highest memory-admitted effective rung.
Every rung can recover through twelve clean batches and measured memory admission up to seven.
Serial probation records an incident-clearance receipt before a rise. Memory refusals are re-evaluated at each boundary.
See [the operator procedure](../../../re/automation/Operations/CaptureGuard/KnownStartupRecovery.md) and [the change record](../../Changes/Research/Supervisor/Runtime/KnownStartupRecovery.md).

## Catalogue attachment recovery

Desktop catalogue capture recovers confirmed registration timeouts and late owned native exits within each group's three-attempt limit.
Inspect the failed worker's `Lifetime.json` and its group's `.Recovery.json` before interpreting a partial or rejected batch.
Unconfirmed exit still blocks launches, and successful sibling evidence remains intact.
See [owned attachment recovery](../../Changes/Research/Workers/SolidWorks/Attachment/OwnedAttachmentRecovery.md) for diagnostic compatibility, evidence limits, and pinned-source deployment requirements.

The consolidated startup recovery policy and its evidence boundary are described in [Startup Capture Consolidation](../../Changes/Research/Operations/StartupCaptureConsolidation.md) and [Startup Exit Evidence and Recovery](../../Gotchas/Research/Supervisor/Runtime/StartupExitEvidenceBoundary.md). Interrupted or unconfirmed startup failures do not qualify clean recovery batches; the native and deployment conditions remain separate.

Omit the comparison report to enable [automatic radius evidence selection](../../Changes/Research/Workers/SolidWorks/Documents/AutomaticRadiusEvidence.md).

[Automatic radius reservation](../../Changes/Research/Workers/SolidWorks/Documents/AutomaticRadiusReservation.md) removes the need to enter a learned digest in advance.

[Midplane sweep learning](../../Changes/Research/Workers/SolidWorks/Documents/MidplaneSweepLearning.md) uses the guarded pair workflow for revolve angles.

[Working sweep comparisons](../../Changes/Research/Workers/SolidWorks/Documents/WorkingSweepComparisons.md) identify native comparisons and validation replays in the same batch.

[Working property inspection](../../Changes/Research/Workers/SolidWorks/Documents/WorkingMassProperties.md) decodes empty text scopes and compares saved mass values with native checkpoints.

[Mass rule reload](../../Changes/Research/Workers/SolidWorks/Documents/MassRuleReload.md) covers publication reuse and automatic native measurement lookup.

[Assembly working queue](../../Changes/Research/Workers/SolidWorks/Documents/AssemblyWorkingQueue.md) describes automatic component intake and child holds.

[Competing extrusion controls](../../Changes/Research/Workers/SolidWorks/Extrusions/ExtrusionControlComparison.md) retain offline comparisons even when native capture is held.

[Up-to-plane references](../../Changes/Research/Workers/SolidWorks/Extrusions/UpToPlaneReference.md) describes the provisional local datum recovery and the outstanding native retarget controls.

[Boss Merge Result](../../Changes/Research/Workers/SolidWorks/Extrusions/BossMergeResult.md) identifies the authored native flag and its byte span on supported boss layouts.

[Extrusion dimension learning](../../Changes/Research/Workers/SolidWorks/Extrusions/ExtrusionDimensionLearning.md) covers owner-local field candidates and retained challenges.

[Extrusion counterexample selection](../../Changes/Research/Workers/SolidWorks/Extrusions/ExtrusionCounterexampleSelection.md) ranks additional training cases and records exhaustion of unchanged evidence.

[Working extrusion reservations](../../Changes/Research/Workers/SolidWorks/Extrusions/WorkingExtrusionReservations.md) explains inactive ownership, restart and sealed evidence intake.

[Competing extrusion admission](../../Changes/Research/Workers/SolidWorks/Extrusions/CompetingExtrusionAdmission.md) reports whether exact reserved controls are disjoint, owned and held by the native guard.

[Guarded working cycle](../../Changes/Research/Workers/SolidWorks/Extrusions/GuardedWorkingCycle.md) describes the two owner profiles, working SDK isolation and current holds.

For parked P04 cases, follow [measured cut recovery](../../Changes/Research/Workers/SolidWorks/Extrusions/MeasuredCutRecovery.md) before resuming the owner.

For source build attribution see [working build receipts](../../Changes/Research/Workers/SolidWorks/Extrusions/WorkingBuildReceipts.md).

For an explicitly precharged held catalogue cohort, the opt-in [capture claim fence](../../Changes/Research/Inference/Capture/PrechargedCaptureClaimFence.md) limits claims to named original jobs and one attempt each. It does not release supervisor holds or replace native admission checks. Use a controller revision that includes the fence.

See [measured timeline owners](../../Changes/Research/Workers/SolidWorks/Extrusions/MeasuredTimelineOwners.md) for per-source feature type comparisons and [cut admission](../../Changes/Research/Workers/SolidWorks/Extrusions/DisjointCutAdmission.md) for validation holds.

See [timeline class learning](../../Changes/Research/Workers/SolidWorks/Extrusions/TimelineClassLearning.md) for the training split, candidate fields and sketch-only checks.

See [working owner transfer](../../Changes/Research/Workers/SolidWorks/Extrusions/WorkingOwnerTransfer.md) for per-file sketch, mirror and extrusion results.

For pinned dependency lookup and child receipts see [working component libraries](../../Changes/Research/Inference/Assemblies/WorkingComponentLibraries.md).

For working SOLIDWORKS assemblies, inspect the [placement receipt](../../Changes/Research/Inference/Assemblies/WorkingAssemblyPlacementReceipt.md) beside the document. The command compares saved transforms and reports selector counts. Missing selectors leave mate topology unresolved even when both placements and component metadata agree.

For typed fillets, see [working tangent challenges](../../Changes/Research/Inference/Offsets/WorkingTangentChallenges.md). The working command selects opposite switch settings independently of radius learning and leaves capture ownership with the supervisor.

For strict working parts, [working property scopes](../../Changes/Research/Inference/Working/WorkingPropertyScopes.md) explains how to distinguish decoded empty fields from missing fields. Check property_read.attached before consuming these scopes.

For a measured constant fillet replay, follow the [working radius model](../../Changes/Research/Inference/Working/WorkingRadiusModel.md) link in this guide and the measured radius path in Results.txt. RadiusModel.json carries the precise field while document.json retains the original reader result.

For bosses and face-supported cuts, inspect [working sketch projections](../../Changes/Research/Bosses/AutomaticFeatureRectangleProjection.md). The working command preserves typed sketch equations and links in feature_rectangles. A provisional sketch cannot authorize native publication.

For missing written scopes, [compile the fork draft cases](../../Changes/Research/Inference/Authoring/OfflineDraftCases.md) to obtain the proposed variation and refusal inputs. Keep these out of the native queue. For working fillet controls the [fixture bridge](../../Changes/Research/Inference/Offsets/WorkingTangentFixture.md) now runs automatically after challenge planning. With no dedicated owner it records a held request.

[Shared route refill](../../Changes/Research/Inference/Capture/SharedRouteRefill.md) uses distinct grid identities for compatible catalogue features. A parked primary remains excluded across its aliases.

[Working revolve profiles](../../Changes/Research/Inference/Sketches/WorkingRevolveProfiles.md) retain source-bound geometry, provisional dimensions and a separate selected-axis status. For extrusions inspect offset_switches in the working receipt independently of the direction flag.

To [resume a working read](../../Changes/Research/Inference/Working/StrictWorkingResume.md), pass --resume with its run directory using the original configuration and runner revision. A second owner is refused. Recovered part metadata is checked separately from fresh learning and admission.

Working runs with automatic learning show [local hole geometry and offset challenges](../../Changes/Research/Inference/Holes/WorkingHoleAndOffset.md). The measured center applies only to the exact retained source. OffsetChallenge.json records a plan without authorizing capture.

[Working feature controls](../../Changes/Research/Inference/Capture/WorkingFeatureControls.md) describes typed operation checks and independent support planning.

[Assembly fixation discovery](../../Changes/Research/Inference/Assemblies/AssemblyStateLearning.md) covers automatic case generation, controller handoff and comparison of reciprocal fixed and floating edits.

### Working assembly controls

Set learning.assembly_staging_host to the path and sha256 of a serial fresh-process host in the working configuration. Inspect assembly_challenge.controller in Documents.json for the durable queue and attempts. Resume the original run with --resume. Staging grants no native allowance. See [assembly staging](../../Changes/Research/Inference/Assemblies/AssemblyStateController.md).

Use [assembly reservation](../../Changes/Research/Inference/Assemblies/AssemblyReservation.md) for a fixed four-case owner policy. Individual batch charges are rejected for this queue.

The [assembly owner handoff](../../Changes/Research/Inference/Assemblies/AssemblyOwnerHandoff.md) attaches a pre-existing fixed policy through learning.assembly_staging_host.owner_policy. With no policy configured the runner only stages jobs.

[Working hole depth and radius replay](../../Changes/Research/Inference/Working/WorkingDepthAndRadius.md) describes the four-role depth challenge and proof-bound validation retries. Inspect the depth challenge in Documents.json and the separate RadiusModel.json for qualified fillets.

[Working batch checkpoint order](../../Changes/Research/Inference/Working/WorkingBatchReadAhead.md) describes the two-pass working command. Review the final report after all inputs have been read and learning has run.

[Scalar batch routing](../../Changes/Research/Inference/Working/WorkingScalarBatch.md) describes the shared training pass, per-source checks and held outcomes when evidence changes.

[Exclusive native hole capture](../../Changes/Research/Inference/Holes/HoleCaptureOwnership.md) describes the shared application owner across support, depth and termination qualification.

When a termination challenge is prepared, the working runner checks the hole model against the strict source and document hashes. Inspect hole_models in the report and hole_model in the part receipt for provisional fields or a hold. The command displays the artifact name or hold reason. This step authorizes no capture.

The runner records tangent_projection and offset_projection separately from provisional switches. Each linked row must match the source path, strict document and projection digest. Through-all hole models need termination evidence but can omit blind depth.

The batch learner replays each exact independent case once per batch after successful verification. Every target still runs its own paired decoder processes and checks the live exposure ledger. Hole recovery retains both capture claim checks. The model now waits for support replay before binding a provisional frame.

Use `learning.tangent_fixture_variant` to select `smooth` or `sharp_exit` under the same owner allowance. The hole learner challenges the saved schema-1 end mode against native simple blind and through-all controls. Inspect the per-feature `hole_ends` receipt even when learning is disabled. Inspect hole_termination_challenge for separate validation needs.

Use the [combined hole qualification owner](../../Changes/Research/Inference/Working/WorkingQualificationOwners.md) for a shared pinned capture policy. The working runner schedules P04 face calibration separately. Inspect `face_calibration_cycle` for holds and proof status. Neither profile grants capture permission on its own.

Source attestation checks the active sketch, hole and face capture configurations in batches. A matching report locates evidence only. Reopening checks and the pinned owner claim remain required.

A saved blind hole provides `depth_m`, `depth_mm` and typed parameter provenance under `hole_ends`. Through-all has no blind depth. Inspect `depth_hold` if only the ending could be decoded. Independent approval still needs varied native controls.

Use [working mate sources](../../Changes/Research/Inference/Assemblies/WorkingMateSources.md) to trace assembly endpoints to component documents. A linked endpoint may refer to a component with holds. Inspect `hole_supports` for saved sketch-hole support references independently of native face validation.

Inspect `hole_diameters` for direct stored radial dimensions and `diameter_owner` on corroborated scalar results. A conflicting value or location holds the learned field.

[Working simple hole fields](../../Changes/Research/Inference/Holes/WorkingSimpleHoleFields.md) are attached on the feature timeline under `solidworks.research_simple_hole` when the end and dimension share one source, owner and sketch. The original feature definition and qualification metadata remain intact.

Run RunSolidWorks.py on a supported simple-hole part and inspect
`solidworks.research_simple_hole.placement` in the feature timeline.
The center uses model millimetres and the unit bore axis points into material.
A placement hold preserves independently decoded dimensions. These fields
remain provisional. Fresh and resumed reads at 2fa209e202 recovered the
same center and axis for blind and through-all controls. Both retained the
SDK text-property warning.

Strict RunSolidWorks.py reads record the SDK empty-manager information
message in `recovered_diagnostics` after attaching verified empty file,
cut-list and configuration scopes. The original document diagnostic remains.
Only this exact resolved message leaves the retry queue. At 944805aa34
the blind and through-all controls both completed fresh and resumed reads
with exit zero and no pending retries with learning disabled. Native
qualification and publication remain separate.

Run RunSolidWorks.py with a learning configuration. When a matching
scalar model can read the source but its native build is unverified,
inspect `scalar_proposal` in Documents.json and the adjacent per-document
ScalarProposal.json. The latter records the assumed build, rule, fields,
source, document and validation pins. It cannot authorize publication,
training or registry admission. A new measurement is still needed.

At 0f16464e48 a modified compression padding bit preserved all uncompressed
streams in the simple-hole control but changed its source digest. The
runner returned exit 3 with a held diameter candidate, matching artifact
digest and no qualified projection.

At a71bcd0764 fresh and resumed strict reads located both simple-hole
endings through the owning graph root and retained depth only for the
blind cut. Both roots were terminal. The CircularProperties replay kept
different file and configuration KitRevision values. Its circular projection
and native record diagnostics still block completion.

Assembly phase measurements now include mate endpoint identities where
available. No mate-bearing fixture has run natively. Surface, thin and cut
sweeps have offline qualification builders. Native acceptance remains open.

Run RunSolidWorks.py with learning enabled to compare a retained extrusion
against its training checkpoint. Inspect `extrusion_candidates` for the
source, owner, document, native measurements in metres and any differences.
A mismatch holds the model before validation planning. Matches remain
training evidence only. Two-direction blind ends also expose both parameters
and byte spans on `solidworks.research_two_direction` in the feature timeline.

At 1e73d9831b a two-direction boss matched 10 and 5 mm. An offset boss
matched 4.1875 mm depth and 5 mm offset magnitude. The mixed run exited
3 with five holds including independent qualification and offset controls.

When assembly mates link to their component documents, learning prepares
parallel-face endpoint controls in MateControls.json. Resume checks both
role plans and their working source bindings before reuse. This calibration
cannot determine the original mate types or authorize capture. At 86e9dfaa60
the planner reused both plans on a three-mate assembly and refused a changed
validation plan. The coincident fixture is available separately.

Sketch block definition and instance builders and three guided pattern
builders passed offline compilation. Native solving and reopen remain open.

For a supported thin boss, RunSolidWorks.py binds the timeline length
to D1 after checking the native owner, dimension identities and byte
spans. Inspect `solidworks.research_thin_extent` for the previous generic
length, both wall values and signed extents. Secondary wall activity and
independent editing remain unqualified. The working reader names the
operation Extrusion while the native measurement calls it ExtruThin.

At 74dbaf928a all four strict real controls returned 10 mm axial depth.
Three had reported 2 mm in the generic length attribute. After correcting
the native type comparison at de321a91f0, replay against the four retained
training checkpoints matched the three lengths. Substituting the first
wall value for depth held the model in every case. This comparison does
not independently qualify the learned rule.

At f776ed120f the linked three-mate assembly selected coincident control
plans and reused them on resume. A changed validation plan was refused.
Concentric and perpendicular fixtures and helix, spiral and XYZ curve
builders passed offline compilation. No new native solver or reopen
measurements were made.

RunSolidWorks.py reports a derived up-to-plane extent in Results.txt
and attaches `solidworks.research_plane_extent` to the timeline owner.
The support, profile and end reference must agree. The derived length
does not populate the absent driving depth. At 14c8c8b601 four real
controls returned 20, 30, 20 and 20 mm with no authored depth.

The full learning runner at cf28b4aafb matched four thin boss checkpoints
using their native ExtruThin identity. The four results remain held for
independent qualification.

When RunSolidWorks.py learns extrusion dimensions that agree with the
working file's native training checkpoint, it can replay the frozen pair
of qualification plans while the capture owner is stopped. This runs
the pinned guard and capture planners offline. It requires disjoint,
reserved inputs and no live controller attempts. Inspect the corresponding
entry in `Challenges.json` under `extrusions.intents`. A compatible proof
does not authorize native execution. A failed comparison stops repeat
attempts for unchanged replay inputs.

RunExtrusionPairs.py reproduced the two thin-boss plans from the
cf28b4aafb replay on guard 3d6f8f40a9 and capture 8f0791af90. The second
pass reused the cached proof. Both runs retained the native scope and
allowance holds with no dispatch.

At 031edfaaf6 the strict fillet command retained R3.75 as displayed
text while binding D1 and the feature radius to the exact 3.7536 mm
stored value. SDK JSON round-trip and learned radius owner replay
agreed on the live value and offset 16602. Edge identity remains open.
At e29ee62f3a MatePlacements.json retained six component matrices from
the three-mate control. These describe occurrence placements only.

At d9e70c3a45 three symmetric boss controls decoded to 10 mm total
and 5 mm on each side. At 88cf78ef75 the assembly placement audit
matched two declared mate classes and retained one unresolved reference.
Neither measurement establishes independent qualification or mate topology.

Desktop workers [publish attachment markers atomically](../../Changes/Research/Supervisor/Catalogue/Scheduling/AtomicDesktopAttachment.md). An unsafe shutdown still requires owner recovery before resuming.

[Outstanding capture charges](../../Changes/Research/Supervisor/Catalogue/Scheduling/OutstandingCaptureCharges.md) prevent a repair handoff from retiring an interrupted recipe.

[Repair conflict recovery](../../Changes/Research/Supervisor/Catalogue/Scheduling/RepairConflictRecovery.md) holds unmerged candidates until their inputs change.

The [sparse feature census](../../Changes/Research/Supervisor/Catalogue/Scheduling/SparseFeatureCensus.md) runs against pinned capture tools before dispatch.

[Overnight registry recovery](../../Changes/Research/Supervisor/Catalogue/Scheduling/OvernightRecovery.md) covers receipt isolation, repair pauses and provider cooldown.

[Measured control learning](../../Changes/Research/Supervisor/Catalogue/Scheduling/MeasuredControlLearning.md) uses reopened native controls and requires separate validation archives.

[Training contrasts](../../Changes/Research/Supervisor/Catalogue/Scheduling/TrainingContrast.md) accompany missing scalar repair tickets without promoting inferred positions.

### Upgrading structure-only captures

When a selected builder gains editable parameters the registry owner preserves its original structure plan under `Plans/Structure`. It schedules separate training and validation roles under the existing allowance. Keep the original receipts and charges. A structure read alone cannot qualify the parameter. See [plan upgrades](../../Changes/Research/Supervisor/Catalogue/Scheduling/StructureUpgrade.md).

The owner can also vary the offset-face chamfer distance and the separate radius-driven perimeter circle. The original fixed circle stays available for replay.

### Working parts from the drained registry

Run `RunSolidWorks.py --config <registry-output>/ScalarRunner.json <file-or-directory>` from the owner revision. The offline runner attaches typed scalar research candidates to strict part receipts. See [typed catalogue](../../Changes/Research/Readers/TypedScalarCatalogue.md). A separate centerpoint slot recipe varies its width while the original fixed recipe remains available.

Integer operation modes such as thin-wall mode participate in selector identity. Two-distance chamfer intervention captures vary one requested side at a time and remain excluded from field learning. The sketch segmentation builder checks the number and length of resulting lines before fixing them.

The perimeter circle, centerpoint slot and parallelogram controls must agree with the reopened geometry and section area before learning. The separate parallelogram-width recipe keeps the original fixed case available.

Partial ellipse comparison requires measured endpoints and arc length in addition to the planar axes. Edge flange capture failures identify the failed creation or rebuild phase. Neither diagnostic establishes a qualified decoder rule.

Use the [training operand comparison](../../Changes/Research/Readers/TrainingOperandComparison.md) to compare raw sketch operands without exposing validation cases.

See [native capture readback](../../Changes/Research/Capture/SolidWorks/NativeCaptureReadback.md) for boundary feature identity, sweep rebuild checks, curve failure stages and partial ellipse length comparison.

Use the [version 2 projection procedure](../../Changes/Research/Readers/SolidWorks/Readback/ScalarProjectionScope.md) for new catalogues. Chamfer study captures are separate from reader scores.

During capture, [repair tickets](../../Changes/Research/Supervisor/Runtime/RegistryTicketProgress.md) can lag the registry summary. Check the final ticket index after drain.

The [ordered sketch relation observations](../../Changes/Research/Capture/SolidWorks/OrderedSketchOperands.md) preserve separate current and definition operand lists.

[Desktop capacity admission](../../Changes/Research/Supervisor/Runtime/RegistryCapacityAdmission.md) checks each batch before the owner charges cases. A timeout leaves the ledger unchanged.

Keep [scalar source history](../../Changes/Research/Readers/SolidWorks/Readback/ScalarSourceHistory.md) with the registry output when retaining or restoring capture evidence.
Preserve the [pending capture marker](../../Changes/Research/Supervisor/Runtime/PendingScalarHistory.md) until the owner drains and reconciles unreported part saves.
Keep the original allowance database for [receipt recovery](../../Changes/Research/Supervisor/Runtime/BoundReceiptRecovery.md) after a writer exits between file creation and charge settlement.

Check [retry archive exclusions](../../Changes/Research/RetryArchives.md) for both [recovery layouts](../../Gotchas/Research/RetryArchives.md) before treating a saved part as independent.
Owner-only repair integration uses a [scoped checkout](../../Changes/Research/RecoveryEvidence.md) when worktree-local configuration is already enabled. Coverage batches retain the previous checkout path.

Require the [verified runner revision](../../Changes/Research/RecoveryEvidence.md) before using [interrupted working results](../../Gotchas/Research/RecoveryEvidence.md).

## Sweep source repairs

For staged changes to the sweep collector or source checker, the owner
compile step also compares managed source selections with the compiled
reader and Python checker. Inspect SweepCompatibility.jsonl in the repair
scratch directory for channel evidence. A failed comparison blocks the
repair. A pass still requires the regular retained replay and native
qualification. See [recovery evidence](../../Changes/Research/RecoveryEvidence.md).
