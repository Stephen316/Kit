# Cancelled review outputs

Run [46557687161](https://github.com/TryUniCAD/Kit/actions/runs/46557687161)
failed in model execution and remained in credential persistence until cancellation.
Its completion job received no selected-snapshot output and skipped both input
recovery and failure publication, although the input artifact had been uploaded.

Do not use the failed job's selected output as the only recovery condition.
The completion job also recovers input after an admitted, budget-reserved review
fails or is cancelled. If recovery fails, it reauthorizes the original mention
and publishes an explicit failure comment without claiming an assessed revision.
Credential token acquisition and persistence each have a two-minute step limit.

[GitHub cancellation behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation)
allows `always()` steps to continue during cancellation. Bound cleanup separately
and retain an independent completion job. The exact cause inside the stalled
credential step is unverified because its job log was unavailable.
