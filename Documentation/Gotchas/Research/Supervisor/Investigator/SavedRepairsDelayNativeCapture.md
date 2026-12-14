# Saved repair intake can hold native capture

## Expectation

An independently ready native capture can run while a model investigates an earlier saved failure.

## Observed behavior

A standing repair profile can select `saved_catalogue`.
The serial programme processes every saved repair group before starting the first native chunk.
The motivating desktop run submitted 34 calls, all returning `needs_evidence`, without collecting new native evidence during that phase.
An available SOLIDWORKS installation does not remove this ordering constraint.

## Workaround and change

Use `--capture-priority` to process sealed snapshots in a background repair queue.
The native lane advances independently when its own controls and resources permit it.
Keep the original plan, native source revision and call reservations when resuming an existing run.
Do not delete repair receipts or restart with a fresh allowance to bypass a consumed budget.

See [capture-priority scheduling](../../../../Changes/Research/Supervisor/Catalogue/Scheduling/CapturePriorityScheduling.md) for commands, evidence and limits.
