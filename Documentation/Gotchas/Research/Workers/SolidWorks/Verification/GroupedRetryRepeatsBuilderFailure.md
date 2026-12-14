# A failed builder can consume the whole catalogue retry budget

## Expected behavior

Flaky infrastructure can use an owned retry after the previous instance exits.

## Observed behavior

A four-case mirror qualification attempted the capture three times and ended after 410.916 seconds.
The campaign verified zero cases.
The reported cleanup failure obscured the initial authoring failure.
A whole-batch retry can repeat an unchanged builder fault without addressing its cause.

## Workaround

Keep the native phase timing and owned lifetime records.
Inspect the primary exception separately from document cleanup and process exit.
Use the isolated canary to find deterministic failures before other cases in the same cohort start.
Start a new pinned run after changing the builder source.
See the [desktop reliability change](../../../../../Changes/Research/Encoder/Desktop/DesktopTrialFailurePrevention.md).
