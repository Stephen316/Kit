# Recover catalogue attachment failures within their group

## Behavior

Task `A08-OwnedAttachRecovery` repairs two missing classifications in the existing desktop catalogue recovery path.
It adds no host option and changes no worker ceiling, source pin, or acceptance flag.

A confirmed registration timeout accepts the current `owned_rot` diagnostic and the older diagnostic with `global_rot`.
The timeout must occur before attachment and the worker must have failed.

Cleanup can observe native exit after the phase monitor recorded its last poll.
A confirmed exit with an integer exit code and no successful forced stop is an unexpected native exit.
This remains true when termination reported access denied before the held handle confirmed exit.
The final owned exit evidence determines retry eligibility, rather than the earlier poll alone.

Both failures use the existing `DesktopPhaseFailure`, retry backoff, and three-attempt group limit.
Only the affected group archives partial output and repeats its phase.
Other groups retain their successful work.
Exhaustion remains a recorded rejection and does not become successful qualification.

Unconfirmed exit blocks retry.
Identity or input validation errors remain failures when cleanup required a successful force stop.
The existing source hashes, verifier baseline checks, retained-file hashes, and measured acceptance requirements remain enforced.

## Incident evidence

The [read-only incident summary](../../../../../../re/automation/Acceptance/CatalogueOwnedAttach/RunTwentyEvidence.json) preserves both lifetimes, diagnostics, hashes, and utilization summaries.
Run20 used source `3d6f8f40a9668cae963b901f21a0d6f6f3556509`, qualification mode, fresh processes, and five desktop workers.

The first worker recorded `owned_rot=581`, zero rejected calls, no attachment, and confirmed forced cleanup.
The classifier incorrectly required `global_rot`, so it bypassed group recovery and failed the batch.
Source `c545150cf6c8a7cf98080f2e6f8b39481c708893` already accepted both diagnostic forms.

The retry worker recorded an identity error before attachment.
Its earlier native poll reported no exit, while cleanup confirmed exit code 1 without a successful force stop.
Termination reported access denied.
The classifier ignored that final exit evidence and again bypassed group recovery.

The native causes of missing registration and the generic identity error remain unproven.
Neither diagnostic proves that another worker caused the failure.
Utilization recorded healthy attached siblings and substantial available memory.
Run19 discovery used a different verification mode, so its completion does not qualify Run20's fresh-process path.

## Verification

The existing process recovery suite now includes current and legacy registration diagnostics, delayed exit, timeout exhaustion, and refusal controls.
The controls retain unconfirmed-exit refusal, identity failure, input validation failure, and post-attachment timeout refusal.
Tests use disposable peer processes, exclusive files, recovery archives, and hashed receipts.
They do not launch a licensed application or claim native qualification.
Execution belongs to the existing complete-suite merge-queue planner and shards.
Remote execution results remain required before acceptance.

This task does not run a canary because the operator hold prohibits one.
No live process, supervisor, guard, source checkout, or cohort is modified.
Documentation review covers source and procedure inspection.
Full language conformance and representative operator evaluation remain unverified.

## Delivery to a later cohort

Opening or merging this PR does not change the running guard's pinned source.
Qualification currently selects the deployment source, while discovery has a separate staged source override.
The capture owner must compose this fix with the approved runner and create a clean, immutable source revision.
At an authorized settled custody boundary, update the deployment source and pins through the existing reviewed release procedure.
Update the discovery override separately if discovery must use the same revision.
Preserve `operator_hold.no_canary`, the existing worker policy, prior evidence, and already prepared cohort pins.
Verify that the next prepared cohort records the new source root and revision before its dispatch.
That deployment is separate work and was not authorized or performed here.

See the [owning register](../../../../../Reference/Research/AutomationSteps.md#a08-ownedattachrecovery) and [attachment diagnostic gotcha](../../../../../Gotchas/Research/Workers/SolidWorks/Attachment/AttachmentFailureClassification.md).
