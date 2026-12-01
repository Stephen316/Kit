# Linked worktree metadata uses the common repository drive

## Expectation

A checkout on D: appears independent of free space on C:.

## Actual behavior

A linked checkout can store its index and object updates in the original repository on C:.
The checkout drive can have free space while index writes fail on the common repository drive.
The reader/writer task encountered this condition during verification and commit operations.

Check the actual metadata location:

```text
git -C <checkout> rev-parse --git-common-dir
```

The [measured progress record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityMeasured.json) records the task's independent-storage recovery.

## Workaround

Check free space on the checkout, common repository and temporary-file drives.
Preserve existing worktrees, indexes, patches and untracked task files.
Create independent Git storage on the drive with capacity.
Copy objects instead of depending on an alternate object store on the full drive.
Verify the remote before any push.

Create a new linked worktree from that independent repository.
Preserve staged and unstaged changes separately.
Compare their patches and trees before switching paths.
Keep the original checkout until all changes are verified.

Sparse paths can reduce [working-file disk usage](ResearchWorktreeDiskUsage.md).
They do not move common Git metadata.
An independent repository also does not change a CAD application's storage requirements.
