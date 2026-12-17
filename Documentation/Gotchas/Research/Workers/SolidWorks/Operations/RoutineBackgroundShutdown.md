# Routine background lifetime can prevent normal shutdown

## Expectation

An idle owned routine exits after its stop marker and `ExitApp`.

## Observation

The 2026-12-09 capture listener attached successfully and served no case request.
After its stop marker, normal exit was not observed.
The held process required termination, while the unrelated-process inventory stayed unchanged.

The routine kept `UserControlBackground` enabled until `ExitApp`.
It also omitted the frame handle used by ordinary native phases.
Those phases use a final read-only stock control, clear background lifetime control and quit that document.
The retained records do not establish an internal vendor cause or a particular modal dialog.
Earlier rejected catalogue batches failed during attachment and do not establish the same shutdown cause.

## Workaround

Use the shared final-control shutdown path and retain its document counts and frame handle.
Close only scratch documents in the proved owned session.
Keep forced cleanup distinct from normal exit.
After proved forced cleanup, seal the original receipts and use bounded fresh-process retries.
Never dismiss an unknown licence, activation or add-in prompt.

See [routine shutdown recovery](../../../../../Changes/Research/Workers/SolidWorks/Operations/RoutineShutdownRecovery.md).
