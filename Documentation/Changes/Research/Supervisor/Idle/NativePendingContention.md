# Native pending reads tolerate ledger contention

The authoring supervisor checks whether native work remains before applying its idle cutoff.
A concurrent ledger writer can prevent that read for longer than its 100 ms timeout.
Previously, SQLite busy errors escaped the check and terminated the supervisor.

The check now treats SQLite BUSY and LOCKED result codes, including extended codes, as possible outstanding work.
The next supervisor poll reads the ledger again.
The read stays bounded and read-only; it does not change jobs, leases, receipts, or recovery ownership.
Unsupported versions, missing tables or files, corruption, and other database failures still propagate.
No command or configuration change is required.

## Verification

The process fixture uses a real SQLite database and an independent observer process.
Two polls during an exclusive writer transaction reported pending work.
After rollback, the observer reported no pending work and the database bytes remained unchanged.
Queued native work, resource availability and Fusion restart-pair behavior were also checked.
Unsupported version, missing schema, missing file and invalid database errors remained visible.
The fixture passed on Windows with Python 3.14.
It is registered in `CatalogueRuntimeTests.py` for the existing complete merge-queue suite.

The original failed shell run, its native captures, store and receipts were not changed or resumed by this fix.
This verification does not establish CAD decoding completeness or native conversion acceptance.
See the [contention gotcha](../../../../Gotchas/Research/Workers/Idle/NativePendingLedgerContention.md).

## Merge follow-up

The 5 December 2026 conflict repair retains the independent desktop batch and CodeQL planning entries alongside this task. Generated views were rebuilt from the combined sources and checked for freshness. Runtime behavior is identical to the existing PR head. Hosted CI, configured review and queue acceptance must complete for the repaired revision.

The subsequent integration of accepted main preserves catalogue-selected job membership inside the same contention guard.
The unrestricted restart-pair behavior and selected-chunk draining rules remain intact.
The combined source retains non-contention error propagation and both owning register sections.
Planning generation, syntax checks, current-head CI and configured review are recorded separately from queue acceptance.

All 17 planning source digests were checked against staged Git blob bytes after regeneration.
The [text normalization gotcha](../../../../Gotchas/Research/Workers/Verification/GitTextNormalizationChangesReceiptHashes.md) explains the working-tree byte distinction.
