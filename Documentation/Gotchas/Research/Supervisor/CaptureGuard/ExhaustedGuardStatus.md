# Exhausted guard status after an earlier failure

A historical failed cohort can leave the Windows guard marked failed even
when capture has drained. Restoring that state as settled would discard
the original failure. Preserve it and allow only offline work for the exact
no-successor reason with zero pending capture batches. Other failures
retain the normal native restoration checks.

See the [cycle procedure](../../../../Changes/Research/Supervisor/Catalogue/Scheduling/DefaultRetainedCycle.md).
