# Idle snapshots do not fence guard admission

Expected: checking zero open ledger attempts and zero SLDWORKS processes would make it safe to stop a guard for a cohort handover.

Observed: the old guard can admit another supervisor after those observations. A running supervisor can also claim its next attempt between snapshots. A pool pause is not a substitute: the recorded incident interrupted an open attempt and lost twelve cases. The new process scenario demonstrates that a supervisor or occupied oracle prevents custody acknowledgement even when a ledger observation is idle.

Use the [cooperative custody protocol](../../../../../re/automation/Operations/CaptureGuard/CustodyHandshake.md). Drain entire supervisors without pausing them, withhold new guard launches, then acknowledge zero open attempts and zero native processes while holding the oracle mutex. The first deployment requires the separately authorized old guard admission-only drain and natural launcher exit. Never use an idle snapshot followed by termination as a replacement. Lease expiry restores admission but preserves any native operation already in progress until its ordinary lifecycle releases the oracle.
