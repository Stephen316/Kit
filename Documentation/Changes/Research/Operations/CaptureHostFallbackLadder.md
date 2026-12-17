# Retain three workers after a five-worker startup failure

The capture guard host policy now accepts three host records: `parallel`, `reduced`, and `serial`.
Their worker counts must be 5, 3, and 1, respectively.
All other host fields must match.
Each host record contains an absolute `path` and its `sha256`.

A startup or attachment failure in a five-worker cohort selects three workers for subsequent cohorts.
A corresponding failure in a three-worker cohort selects one worker and records `incident_needs_repair`.
That last transition is a repair incident, not normal operation.
The policy retains three workers after a clean cohort because automatic promotion lacks native acceptance evidence.
Existing sealed cohorts retain their selected host.

The policy reads native attempt evidence from either supported catalogue directory layout.
A feature failure after successful attachment does not trigger a worker-count reduction.
Fallback receipts retain prior transitions and survive a guard restart.

The subprocess integration smoke passed against real filesystem host records, schedule receipts, and lifetime receipts.
It checked 5-to-3-to-1 transitions, restart persistence, and refusal to reduce workers for an attached cut-feature failure.
This smoke does not establish native concurrency or memory acceptance.
The separate operational successor completed its first capture batch on attempt one using the original deployed source pin.
Five simultaneous native processes were observed, with a minimum sampled 10.37 GiB free memory.
These observations qualify that operational handover, not the unrun cut-axis correction.
For an observed process-stop wrapper error, see [WMI optional method dispatch](../../../Gotchas/Research/Supervisor/Runtime/WmiOptionalMethodDispatch.md).

The [implementation](../../../../re/automation/Operations/CaptureGuard/ParallelHost.py) is research tooling.
The shared complete-suite planner discovers [HostLadderTests.py](../../../../tests/Research/Inference/Authoring/Recipes/HostLadderTests.py).
