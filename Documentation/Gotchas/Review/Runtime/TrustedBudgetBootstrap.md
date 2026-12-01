# Review configuration comes from trusted main

Expectation: a review of a proposed budget change can use that proposed allowance. Actual behavior: review admission and execution load the registry from the trusted default branch, so PR #432 still used the old 100-cent cap and stopped without a verdict in [run 46534963021](https://github.com/TryUniCAD/Kit/actions/runs/46534963021).

Land a separately approved minimal configuration change first, then request a new review under the newly trusted allowance. Do not force an approval, dispatch an unauthorized comment or bypass queue acceptance. Increasing the allowance does not guarantee completion; inspect the next run's actual usage and verdict.
