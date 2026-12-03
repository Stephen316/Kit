# Ordinary CI can stay missing after removing a pull request from a stack

## Expectation

An open pull request with a valid test merge should run its ordinary pull request workflows.

## Observed behavior

The original [PR #441](https://github.com/TryUniCAD/Kit/pull/441) revision had 23 workflow runs.
All used `pull_request_target` or the managed Code Quality event.
No run used `pull_request`.
GitHub restored the test merge after the stack was removed and its parent was repaired.
The restored test merge still had no workflow runs.
The REST pull request response still showed the previous base `a0ef4d2e`.
The live base ref and the first test merge parent both identified `ccd66a407`.
The [CI aggregate](https://github.com/TryUniCAD/Kit/actions/runs/46730565079/job/142940464337) reported the missing checks.

## Workaround

Verify the live parent branch, the test merge parents, and the existing pull request head.
When the parent has relevant repairs to integrate, merge that parent into the pull request branch with a normal push.
On PR #441, the real parent integration triggered ordinary [pull request workflows](https://github.com/TryUniCAD/Kit/actions/runs/46747540916).
The recovered workflows then reported the code and policy failures that the aggregate could previously only report as missing.

The [CI recovery record](../../../Changes/Fusion/Adapter/NativeEvidence/FusionReaderWriterCiRecovery.md) lists the observed failures and repairs.
