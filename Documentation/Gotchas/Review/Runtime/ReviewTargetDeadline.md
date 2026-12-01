# Review target and execution deadline

`AccountReview.TargetSeconds` was added to the requested review timestamp for
timing reports. It did not control model execution: `RunModel` passed a literal
300-second timeout to `RunProcess`.

Use the separately validated trusted `ExecutionSeconds` setting for model
execution. Keep timing targets and spending caps separate. Run
[46612872261](https://github.com/TryUniCAD/Kit/actions/runs/46612872261)
demonstrates the old time stop below the reported spending allowance.
