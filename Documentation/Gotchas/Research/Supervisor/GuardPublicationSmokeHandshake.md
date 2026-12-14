# Guard publication smoke needs a writer handshake

## Expectation

Holding the status file for a fixed interval is enough for the child writer to exhaust its retries before the handle is released.

## Observed behavior

On 2026-12-14, the original publication smoke reproduced the protected-reader error, but its child started slowly enough that all three publications succeeded after the handle was released. The fixed delay did not establish that the writer had attempted publication during the lock.

## Workaround

Wait for the child's first result while retaining the protected handle, require that result to report a busy publication, then release the handle and check later recovery. Bound the wait so a stalled child is reported as a failure.
