# Reader metadata rejection can stop independent capture

## Expectation

A decoder refusal preserves native evidence and does not invalidate unrelated ready native authoring jobs.

## Observed behavior

The desktop catalogue retained 36 native-verified samples, but its resident reader recorded 72 metadata structural-limit failures.
The catalogue published a failed report with pending native jobs.
The serial programme rejected the child exit before retaining that report as a chunk snapshot.
Its failed receipt therefore recorded no catalogue snapshot, despite the preserved catalogue report and object store.

## Recovery boundary

Capture priority can preserve this exact known failure as a separately bound snapshot.
The observed child exit, original failed receipt and published report must agree.
The reader must have exited cleanly without a memory failure or cancellation.
The new controller can then resume the existing native queue through its normal controls and ownership locks.
The original receipt, metadata guard and failed outcome remain unchanged.
An unknown failure or contradictory evidence stops recovery.

This procedure does not repair decoding or establish portable conversion acceptance.
See [capture-priority scheduling](../../../../Changes/Research/Supervisor/Catalogue/Scheduling/CapturePriorityScheduling.md).
