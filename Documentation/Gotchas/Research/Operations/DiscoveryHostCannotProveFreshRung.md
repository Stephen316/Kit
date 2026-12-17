# A discovery host cannot prove a fresh worker rung

The guard records the memory-admitted fresh rung before it selects a cohort's capture mode.
For discovery, the stored generated-host record can identify a multi-worker fresh rung.
The same entry's capture-host record identifies the batch-owned document-reopen host that actually ran.
A discovery schedule must therefore not contribute evidence to the fresh rung.

Compare the capture-host record with the generated-host record before sending a cohort to the fresh recovery observer.
Use the generated-host record for older entries that predate the separate capture-host record.
The [disposable replay](../../../Changes/Research/Operations/KnownRecoveryDefault.md) exercises the host mismatch at the refill boundary.
