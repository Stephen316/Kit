# Sparse integration checkouts need unchanged transitive fixtures

## Expectation

Applying every changed source and test file to a sparse verification checkout appears sufficient to run the new integration cases.

## Actual behavior

A changed SOLIDWORKS property test launched the unchanged `re/tooling/sw2026/part_text/CheckBinaryPartText.py`, which was present in the Git index but absent from the sparse working tree. After that helper was materialized, it still needed unchanged fixtures under `re/solidworks/v2026/corpus/ladder/` and `re/solidworks/v2026/corpus/part-properties/`. Both attempts failed before testing the intended behavior.

The [expanded compatibility record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityExpansion.json) retains the original failed run, failed isolated retry and successful fixture-complete retry with separate JUnit digests. The source/index tree remained unchanged.

A later sparse selection update removed a tracked fixture that `git apply` had previously materialized outside the persistent selection.
Thirteen integration cases then failed before reaching their intended checks.
The [intake verification record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityIntake.json) retains that initial run and the successful 13-case retry.
Its source/index tree also remained unchanged.

## Workaround

Inspect the test's actual process entry point and input paths.
Include applied tracked fixture paths in the persistent sparse selection before updating that selection. Add their tracked dependency subtrees to the existing sparse selection with `git sparse-checkout add`, then rerun the affected case. Preserve the earlier failure records and distinguish a checkout correction from a source repair. Confirm the composed tree hash did not change; avoid replacing or weakening the fixture.

This differs from an [unpopulated sparse index](../Research/Workers/Verification/SparseWorktreesNeedIndexPopulation.md). Avoid a broad restore that can [hydrate the whole worktree](SparseWorktreeRestoreCanHydrateEverything.md).
