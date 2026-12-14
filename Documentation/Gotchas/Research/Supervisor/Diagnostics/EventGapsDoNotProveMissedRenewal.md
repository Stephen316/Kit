# Supervisor event gaps do not prove missed renewal

## Expectation

A long gap in the supervisor log appears to identify a stopped renewal loop.

## Observed behavior

The historical supervisor did not log ordinary passes or successful heartbeats. Its synchronous renewal, claim, settlement and resource-sampling paths share the supervising thread. A 91-second event gap and a later expired lease establish the failure chronology, but do not identify the blocking call or prove that no heartbeat succeeded inside the gap.

The two incident sessions had already been removed when inspected. Current claim files cannot reconstruct an earlier attempt's last successful heartbeat. The ledger event stream records expiry but not successful heartbeats.

## Workaround

Retain the [passive timing diagnostics](../../../../Changes/Research/Supervisor/Diagnostics/PassiveLeaseTiming.md) with the supervisor log. Attribute blocking only from an observed stack or measured operation duration. A read-only SQLite connection can still hold a shared lock in DELETE journal mode. Monitoring should use `mode=ro`, a three-second timeout, bounded queries, `fetchall`, and explicit connection closure before output, sleep or other I/O. Retry a locked observation later. Do not retain a cursor or transaction across polling intervals. This practice reduces contention risk; it is not proof that monitoring caused these incidents.
