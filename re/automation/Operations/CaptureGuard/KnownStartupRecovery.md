# Startup retry classification and recoverable ceilings

Task A08-KnownSignatureRecovery. Owner: implementation worker with programme coordination.
Project item `PVTI_lADOFJcHKs4BtfoKzhQZjP8` is verified In Progress. Delivery: PR #582.
Dependencies: #573/#577 host and memory ladder, retained WER/lifetime evidence, reviewed installation boundary.
Exit: process evidence and current-head configured review; native deployment acceptance remains separate.

## Observation and memory API

`ParallelHost.observe(entries, free_memory_bytes=measured_free, budget=installed_budget)` processes new completed schedule evidence.
The caller must supply a fresh free-memory measurement and the unchanged installed budget for a rise.
`PatchRecoveryGuard` binds both guard observation boundaries to those measurements.
It patches reviewed source only and refuses absent or ambiguous anchors.
The memory policy retains the six-GiB reserve and its hash-bound native group estimate.

Future observations exempt exactly one successful same-manifest/phase retry with complete native identity and confirmed attachment and exit.
This explicitly loosens #582's signature requirement; historical reclassification below retains that requirement.
Failed intermediate retries, missing identity, unconfirmed exits, timeouts, resource stops, and repeated failures retain fallback.
Two observed startup exits within 600 seconds also retain fallback across jobs and persisted observations.
The interval is an operational policy choice, not a measured correlation window.
Each new exemption records both lifetimes and their hashes without describing an unknown exit as a known crash.
Only an unexpected pre-attachment native exit qualifies for a crash drop.
A live attachment failure followed by planned owned cleanup is a separate observation.

## Historical reclassification

Prepare a `historical_host_reclassification` JSON receipt with owner, reason, previous_sha256, and drops.
Each drop pins its copied lifetime and schedule; their hashes must equal the original fallback evidence.
Keep the complete sibling lifetime roster beside that schedule.
Known-signature drops also pin the WER report and event XML.
A `classification: non_exit_startup_observation` instead requires explicit false unexpected_native_exit,
true exit_observed, true forced_stop, and a null native_exit_code.
This preserves the distinction between an observed cleanup and an unexpected native exit.

Call `ParallelHost.reclassify(record, free_memory_bytes=measured_free, budget=installed_budget)` at the reviewed boundary.
The method revalidates every proof and recomputes the original ladder with only the justified classifications removed.
It chooses the highest memory-admitted rung and records every admission decision.
If no rung is admitted, it refuses the transition rather than inventing memory.
The new installation observation floor prevents older schedules from reapplying historical drops.
Both original entries, their history and their exact byte archives remain intact.

The copied live audit classifies Run13 as a known-signature successful retry.
Run11 explicitly records no unexpected exit, a null native exit code and confirmed forced owned cleanup.
It receives a non-exit observation reclassification; it has no successful same-manifest retry and is not described as an exempt crash.
With sufficient measured memory, the copied history selects seven. Installation uses current measured memory.
The private bundle retains all original paths and SHA-256 values outside Git.

## Probation and incident clearance

Each rung needs twelve consecutive new clean completed batches at that rung before one rise.
All lifetimes must show attachment and confirmed exit; rejected, failed, and checkpoint-reused batches break the streak.
A completed batch with a proved exempt successful retry counts toward probation and does not reset it.
Every qualifying exit and every rise resets the counter.
The maximum rung is seven. Three-to-five and five-to-seven require independent fresh probation.

A serial incident blocks the rise until a recorded repair receipt exists.
After twelve clean serial batches, the controller creates a predecessor-bound host_incident_repair receipt from their pinned evidence.
It records that clearance before attempting the memory-gated rise. This is a concrete probation-only recovery path.
Operators can also call `ParallelHost.repair(record)` with a reviewed predecessor-bound repair receipt and retained evidence.
That manual path resets probation and never changes historical entries.

A memory refusal retains the rung and records its reason.
Memory is re-evaluated at every observation and cohort boundary, even without another batch.
A later admitted measurement consumes the completed probation and permits exactly one rise.
Identical refusals do not append duplicate fallback receipts.
The separate progress journal retains the current probation, without rewriting fallback history.

## Evidence and verification

Retain ParallelHostFallbackJournal, ParallelHostProgressJournal, ParallelHostRepairReceipts and ParallelHostWer.
Pointer replacements archive exact old and new bytes under SHA-256 names.
Legacy timestamped archives and nested historical entries remain intact.
Duplicate observations bind both lifetime path and hash; distinct jobs cannot hide behind identical bytes.

Run `CheckKnownRecovery.py UNUSED_DIRECTORY` with the pinned Python runtime.
The shared complete suite discovers KnownRetryTests.CheckKnownRetry and launches the real filesystem probe.
Forty-seven scenarios cover future signature-independent retries, historical signature and identity, missing WER, repeated and intermediate failures,
incident receipt creation, each recovery rung, twenty-four clean batches from three to seven,
memory refusal and later admission without another batch, an evidence ceiling kept through low memory at reclassification, renewed fallback and historical classification.
Optional arguments name a read-only fallback copy, deployment-policy copy and reclassification proposal.
Those checks preserve the source copy and report its memory-admitted effective rung.

The rate audit found five fully evidenced exemptions and seven non-exempt exits among 986 starts.
Twelve batches are a short operational probation, not a statistical or native repair qualification.
At the observed non-exempt rate, twelve independent starts have approximately 91.8% probability of no event.
This weak confidence relies on immediate renewed fallback and continued measured admission.
Native acceptance remains mandatory for claims about repaired CAD behavior.
The current operator hold prohibits canaries; these process checks do not authorize one.
See the [capture profile preparation and restoration procedure](Profiles/StartupProfile.md) for the separate Marketplace experiment.
