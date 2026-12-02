# PR preflights still require inline phase selection

## Expectation

A new PR-only workflow job needs only its job-level event condition.

## Actual behavior

The shared workflow contract also requires every independent light job to read the trusted base phase marker before setup.
PR 448 omitted that step from its reviewer and Bandit preflights.
The candidate failed `CheckInlineFlow[queue-WorkflowQuality]` and `CheckInlineFlow[denied-WorkflowQuality]`.
Both failures came from the same omission, on different shards.
See [candidate 56ce3a94216b415bf406fc1c4b1bfd80082bd827](https://github.com/TryUniCAD/Kit/actions/runs/46766154125).

## Workaround

Keep the job-level PR event condition. After checkout, invoke the existing `ReadPhase` anchor.
Gate setup and execution on the selected PR or legacy phase.
Malformed markers and denied access must fail the selector instead of running checks with unverified phase inputs.
The reviewer preflight also runs the existing inline-phase process checks so later omissions fail before queue enrollment.
See [inline PR phase selection](../../../Changes/Ci/Scheduling/InlinePrPhaseSelection.md).
