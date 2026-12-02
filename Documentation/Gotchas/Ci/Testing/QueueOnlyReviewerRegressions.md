# Queue-only reviewer regression discovery

## Expectation

A green PR has already exercised reviewer collection and budget-publication compatibility.

## Actual behavior

Those processes previously ran only in the complete candidate suite.
A stale budget fixture and an oversized Linux process argument rejected successive candidates.
See [the investigation and exact runs](../../../Changes/Ci/Testing/EarlyQueueRegressions.md).
Cancelled workflows following a rejection do not prove additional flaky tests.

## Workaround

Run the bundle and budget-publication processes in PR CI before enrollment.
Keep the complete candidate suite to verify the combined revision.
Send large fixture requests through stdin, rather than a single process argument.
