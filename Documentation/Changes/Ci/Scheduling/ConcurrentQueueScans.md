# Concurrent queue scans

Security scanners now depend on workload admission rather than test collection and shard planning. They start concurrently with planning, retaining every scanner command, candidate revision and acceptance dependency. Manual audits retain SHA validation, trusted admission-harness checkout and queue-idle priority before either planning or scanners start. Independent PRs and candidates retain their existing concurrency keys; no shared lane or matrix throttle is added.

CI policy and pytest compatibility now also execute on PRs and main cache-warming runs, while retaining candidate execution. PR aggregation requires the policy job in both phases. The real acceptance-shell regression includes admission failures, cancellations and skipped outcomes. This explicitly uses the requested exception to the 45-second phase allocation: earlier duplicate validation is intentional.

## Evidence

[Candidate 47071976744](https://github.com/TryUniCAD/Kit/actions/runs/47071976744) spent 86 seconds in planning (09:01:46–09:03:12 UTC). Scanners started at 09:03:14. Gitleaks finished at 09:11:57 after 523 seconds and determined the acceptance tail. Removing the planning dependency can overlap this work; actual improvement requires a new candidate measurement.

All Linux and native platform test shards passed in that candidate. CycloneDX and Grype failed; their existing compatibility repair belongs to PR435. Cancelled sibling workflows are not evidence of additional test failures. Existing reviewer, conversion and Bandit PR preflights remain enabled, as do type and steering checks in both phases. Full acceptance remains on the candidate.

## Verification

Workflow and CI allowlist inspection performed against main 23a4776e93990f432935665684723af44b3db8b2. Remote checks and configured review are pending. No throughput improvement or queue acceptance is claimed before measured execution.
