# Cooperative guard custody handshake

The operational capture guard can drain existing cohort supervisors without pausing open attempts, acknowledge a measured idle boundary under its launcher and native oracle mutexes, and hold admission for a bounded requester lease. Request completion, timeout and protocol failure restore normal admission. Native work retains its existing lifecycle; expiry never aborts it.

The unarmed recovery hook queues a request before the Run12-to-Run13 admission decision. Its service measures independent P02 five-worker and seven-worker rungs through the existing native scheduler and #577 promotion gate. It reloads the accepted fallback policy on handback. Missing fix evidence, failed native qualification and expired custody refuse promotion.

See the [protocol, staging, deployment and arming procedure](../../../../../re/automation/Operations/CaptureGuard/CustodyHandshake.md). No live guard, capture process, sealed cohort, ledger or pinned source was modified. Initial deployment remains separately authorized; native recovery success is unproven.

Verification: the designated Windows Python process scenario passed, and the shared HostLadderTests suite passed five cases. Candidate patch compilation and unarmed staging passed. Initial local pytest setup lacked permission for its default temporary parent; rerunning with a fresh workspace temporary directory passed. Current-revision remote CI/review and merge-group acceptance are separate gates, not established by these local checks.
