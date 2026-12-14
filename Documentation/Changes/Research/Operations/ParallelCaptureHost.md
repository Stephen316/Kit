# Generated capture host selection

Task `B13-SW-PARALLEL-CAPTURE` is owned by the parallel capture implementation agent.
It depends on the pinned catalogue desktop scheduler and the separate guard restoration
PR #567. The scope is future generated cohorts only. Existing sealed cohorts retain
their host, configuration hashes and launch baselines.

`re/automation/Operations/CaptureGuard/PatchParallel.py` prepares a new guard source
from a matching restored guard. Supply `--source` and a new `--output` path. It refuses
unexpected patch boundaries and never overwrites a runtime guard.

Deployment data must provide `generated_host_policy.serial` and `.parallel`, each
with `path` and `sha256`. The serial host uses one worker; the parallel host differs
only in its five workers. Both require group size one, staggered scheduling, an
1800-second oracle wait and `fresh_process` verification. Group size one limits
retained documents per native process. Five is a concurrency ceiling; resource
admission can reduce actual concurrency. This does not establish a throughput gain.

Each new cohort receipt records the selected host and hash. A failed or partial
desktop schedule with phase evidence of a native exit before attachment, owned
registration timeout or owned attachment failure writes `ParallelHostFallback.json`.
Subsequent generated cohorts select the serial host. The receipt is persistent and
records evidence paths and hashes. Existing cohorts are never rewritten. Failures
after attachment do not alone establish startup failure. Corrupt evidence or changed
host hashes fail closed. No captured CAD, vendor software or machine configuration
is included here.

Run `CheckParallel.py` with the guard interpreter for process-boundary verification.
It uses temporary hosts and recorded phase-shaped fixtures, without launching CAD.
The focused checks cover selection, failure classification, durable fallback and
host mutation refusal. Live handover and five-process native acceptance remain
separate operating evidence; this entry does not claim either has passed.
The focused smoke passed on native Windows with the guard's Python 3.14 interpreter.
Patch compilation against the restored guard and repeated-patch refusal also passed.
The historical attachment-failure detector matched retained evidence during a read-only check.
Changed Markdown passed Prettier and the scoped diff passed whitespace validation.
Delivery is [PR #568](https://github.com/TryUniCAD/Kit/pull/568).

Install only after a custody-verified stopped-guard handover. Archive old evidence,
verify every surviving launcher and descendant identity, preserve source/config
pins, original progress baselines and refill counters, and seal new adoption
receipts. Launch only through the documented detached WMI process creation route.
Do not replay incident-specific restore identities. Keep the existing guard alive
when a safe handover has not been established. Read status with read/write/delete
sharing; `SharedStatus.py` preserves those semantics on guard startup.

The native mutex, per-batch session limit, supervisor ceiling, reserved memory,
admission floors, no-progress rules, refill thresholds and publisher retries remain
unchanged. No conversion support boundary changes. Exit requires the local smoke,
current-head review and custody-verified deployment evidence. Project synchronization
and actual execution evidence are recorded with the delivery receipt.

The [generated counts recovery](GuardGeneratedCountsRecovery.md) fixes the first-refill status failure and records the separate stopped-guard handover. Five-process acceptance remains pending.
