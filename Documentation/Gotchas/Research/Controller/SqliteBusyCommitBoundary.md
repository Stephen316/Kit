# SQLite busy commits retain their transaction

## Expectation

A brief database lock should delay a controller request without discarding its result or stopping the supervisor.

## Actual behavior

The original controller used a 30-second busy timeout and closed its connection after a failed commit.
That close rolled back the metadata transaction.
Its error wrapper discarded the SQLite message and code.
A03 converted the rejection into an exception, which could terminate admission.
Claims and output intake can publish files before their metadata commit.
Replaying the complete command after a failed commit is therefore unsafe.

A disposable sixteen-process reproduction held a writer for 33 seconds.
Thirteen original claims failed with the same wrapper as the historical crash log.
This proves the contention failure path, but cannot recover the historical log's missing error text.

## Resolution

Retry only supported SQLite admission statements and the same active transaction's busy commit.
Keep artifact publication, leases, ownership, and accounting inside their original operation.
Retain the rollback journal and full synchronization.
Record error text, `sqlite_errorcode`, and `sqlite_errorname`, including terminal non-busy failures.
Keep the supervisor's standard error with its structured event output.

The retry deadline is 90 seconds from store construction.
Longer contention fails explicitly, and existing lease deadlines can still reject stale work.
Do not treat retries as authorization to extend a lease or repeat an ambiguous claim.
Do not copy a live SQLite database to diagnose this failure.

See [the change and process evidence](../../../Changes/Research/Controller/SqliteContentionRecovery.md).
SQLite documents that a busy commit retains the transaction and can be retried.
See [SQLite transaction control](https://www.sqlite.org/lang_transaction.html).
