# Passive supervisor lease timing

The supervisor records `lease_renewal_started`, `lease_renewal_finished` and renewal error durations in its existing event output. The start record includes the scheduled time, actual lateness and the loop's supplied wall time. The finish record includes elapsed monotonic time and the returned lease expiry when available.

A separate diagnostic thread checks loop progress once per second. After five seconds without a new pass, it appends a stack sample to `STATE/lease-watch.jsonl`, at most once per five seconds. Each record contains process and thread identities, wall and monotonic gaps, and up to 24 frames with filename, function and line number. It records no locals, arguments, source lines, lease tokens or full paths. It does not open the controller database.

No configuration is required. The observer starts after supervisor ownership acquisition and stops when the run returns. Diagnostic write failures stop the observer and produce `lease_watch_unavailable` at shutdown. The diagnostic file is append-only; operators must include it in their existing log retention procedure. It is not a receipt or acceptance record.

The observer cannot run while the process is suspended or while native code holds the GIL. A stack sample identifies an observed wait, not its causal owner. Compare its clock gaps and stack with renewal start/end events, controller events and operating-system evidence. This change does not prevent lease expiry or establish the historical cause of either reported incident.

## Verification

The process regression failed before implementation because `LeaseWatch` was absent. With the implementation it passed using Python 3.14 on Windows: a real blocking child-process wait produced three sanitized delayed-loop samples, and the observer joined after shutdown. The test is collected by the existing complete-suite planner and selected by the Windows and macOS platform shards. Remote CI and merge-group acceptance remain separate gates.

The [sanitized incident findings](../../../../../re/automation/StaleLeaseFindings.json) retain the confirmed chronology and unproven hypotheses. No live capture, pinned checkout, ledger row, receipt or cohort configuration was changed.
