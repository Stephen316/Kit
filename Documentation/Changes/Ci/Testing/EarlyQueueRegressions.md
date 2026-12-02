# Early queue regression checks

## Behavior

PRs now run reviewer bundle, budget publication and scheduler process checks before queue enrollment.
A separate PR job runs the same Bandit command as candidate acceptance.
Both jobs are registered in the phase manifest and become required by the trusted aggregate after landing.
The existing aggregate continues to require its former jobs during this rollout.

Candidate acceptance retains the complete suite and security scans.
These PR checks move failure discovery earlier; they do not reuse PR outcomes as candidate acceptance.
No test, assertion, scanner rule or protected check is removed.

Runtime-enabled Linux planning now targets 600 test-seconds and at most 500 cases per shard.
The former values were 1,200 test-seconds and 1,000 cases.
The existing 256-shard ceiling, dependency-qualified result reuse and completeness report remain unchanged.
Legacy resource configurations retain their former limits.
More shards increase runner setup cost and can increase scheduling contention.

## Investigation

The scope is `QueueEarlyRegression20261201` on branch `fix/queue-failures-20261201`, owned by `jdharcourt`.
Native project synchronization is pending because the available credential lacks `read:project`.

[Candidate 46715001759](https://github.com/TryUniCAD/Kit/actions/runs/46715001759) failed reviewer bundle and budget publication processes.
The budget fixture expected $40 while the generated notice used $100.
[Candidate 46724771172](https://github.com/TryUniCAD/Kit/actions/runs/46724771172) failed the same bundle process with a Linux argument-size error.
Current main transports the large fixture request through stdin and uses the updated budget expectation.
These failures were deterministic fixture regressions, not evidence that the queue randomly loses tests.

[Candidate 46753799410](https://github.com/TryUniCAD/Kit/actions/runs/46753799410) failed Bandit on two XML SAX imports in an incoming SOLIDWORKS writer.
That file is absent from this task's main baseline; its delivery owner must repair the finding.
The PR preflight detects that class of finding before enrollment without suppressing it.
Cancelled sibling workflows are not counted as independent test failures.

[Passing candidate 46746190453](https://github.com/TryUniCAD/Kit/actions/runs/46746190453) took 11 minutes 37 seconds from creation through acceptance.
Planning took 98 seconds. The longest Linux shard took 8 minutes 57 seconds.
The smaller planning limits address this measured critical path; no live speed improvement is claimed before candidate execution.

## Verification

Baseline: `25270455c025d33a67997d7430fe0be7394c8684`.
The scheduler process regression checks assert the reduced limits and unchanged legacy behavior.
At `170b32b19e8aa753cb95f4d541cf41b5ebb89108`, 500 reviewer, publication, scheduler and aggregation process checks passed locally in 98.41 seconds.
Planning freshness, scoped Black and Prettier checks, and `git diff --check` passed.
[PR 448](https://github.com/TryUniCAD/Kit/pull/448) still requires current-head CI and configured review.
Native queue acceptance remains deferred without explicit merge authorization.

## External timing audit limit

The requested `ci-speedup` full-history audit timed out during collection after 900 seconds.
No findings report was produced; its failed run proves no additional optimization or measured savings.
See [the installed tool limitation](../../../Gotchas/Ci/Testing/CiSpeedupHistoryTimeout.md).

## Candidate phase-contract repair

[Candidate 56ce3a94216b415bf406fc1c4b1bfd80082bd827](https://github.com/TryUniCAD/Kit/actions/runs/46766154125) failed two inline-phase workflow scenarios.
The new preflight jobs omitted the trusted phase selector required before setup.
Both jobs now invoke the existing selector and gate their later steps on PR or legacy admission.
The reviewer preflight also executes `tests/Policy/InlinePhaseTests.py` before queue enrollment.
Every existing assertion, scanner rule and candidate check remains enabled.
See [the phase-contract gotcha](../../../Gotchas/Ci/Scheduling/InlinePreflightPhaseGate.md).

## Generated budget fixture repair

[Candidate a13ba8d53b4918ad61c7514aa295f1e3cc072cf5](https://github.com/TryUniCAD/Kit/actions/runs/46775925697) failed a pressure-fixture setup assertion.
Current planning inputs exceeded its padding basis before the existing identical-target sharing representation was accounted for.
The fixture now accounts for lossless sharing before calculating padding, matching the established context-budget fixtures.
The 900,000-byte cap, complete input, no omission and two verified receipt assertions remain fixed.
Additional assertions require the exact padded body and actual target sharing in the production result.
PR CI now runs the generated-budget process case before queue enrollment.
See [the pressure-fixture gotcha](../../../Gotchas/Ci/Testing/GeneratedBudgetSharedTargets.md).

The repaired case passed locally in 23.56 seconds.
All 28 generated-coverage and context-budget process scenarios then passed in 272.68 seconds.
Current-head remote CI, configured approval and native queue acceptance remain pending.
