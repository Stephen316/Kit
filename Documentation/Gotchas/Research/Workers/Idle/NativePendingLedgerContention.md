# Native pending reads can encounter a writer lock

## Expected behavior

An authoring supervisor should continue tending sessions while another process commits ledger updates.
Its idle observer must not treat an unreadable snapshot as proof that no native work remains.

## Observed behavior

The shell qualification run on 2026-12-05 exited in `HasNativeWork` when `PRAGMA user_version` raised `sqlite3.OperationalError: database is locked`.
The observer used a read-only connection with a 100 ms timeout.
The exception escaped the run loop after the native cases had completed.
The traceback does not identify which process held the conflicting transaction.

## Handling

Only SQLite BUSY and LOCKED codes now retain the pending-work condition until the next poll.
Other errors still fail explicitly.
Do not change source pins, edit leases, recapture completed native cases or overwrite the failed receipt to recover an interrupted run.
Use separately recorded supported recovery with the original worker and evidence provenance.

The [change entry](../../../../Changes/Research/Supervisor/Idle/NativePendingContention.md) records real concurrent-process verification.
SQLite documents [primary and extended result codes](https://www.sqlite.org/rescode.html).
