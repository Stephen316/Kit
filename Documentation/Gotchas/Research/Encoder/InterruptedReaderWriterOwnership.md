# Interrupted reader-writer controllers require ownership inspection

Expected: resume should safely continue a durable reader-writer programme after its controller exits unexpectedly.

Observed: a parent controller can exit while its separately owned finite desktop batch still runs. Starting a replacement batch could overlap the native application owner, and an unsealed batch result does not prove process cleanup.

Workaround: the continuous reader-writer controller retains `DesktopProgrammeActive.json` before launching a child and refuses an unsealed interrupted batch. Inspect and drain the original native owner, retain its logs and measurements, and start a new programme directory. Only an already sealed receipt permits recovery without rerunning that batch. The [controller change entry](../../../Changes/Research/Encoder/Desktop/ContinuousReaderWriterBatches.md) describes the evidence and draining controls.
