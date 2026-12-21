# Lease expiry leaves the native session uncertain

The ledger's execution ID identifies an attempt row. The supervisor names
its session directory independently and can remove the session packet on
recovery. The numeric ID cannot recover that directory. Expiring a lease
also leaves open the possibility of a late write.

For a single-attempt private batch, keep the worker's durable
[attempt binding](../../Changes/Research/InterruptedProjection.md) with
the original run. Reconcile native lifetimes independently before a final
scan. A missing file on an earlier pass does not prove it was never saved.
