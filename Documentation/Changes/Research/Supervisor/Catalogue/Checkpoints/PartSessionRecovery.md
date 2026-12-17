# Continue the part roster after a failed offline reader

Run the existing `SuperviseResearch.py CONFIG` with
[paired part reads](../Scheduling/PinnedPartDiscovery.md). When the
worker exits unexpectedly, the supervisor compares the pinned roster
with the attempt saved before dispatch. Only a strictly larger number
of checkpointed sources in the running roster allows another worker.
The worker rechecks completed pairs, skips held sources and opens new
reader processes for untouched files. A broken response holds its source.
An existing output with no matching checkpoint stays untouched and held.
Inspect Parts.json and Parts.log for the refusal and the recovery boundary.

A stalled roster needs investigation. The same attempt cannot repeatedly
start a worker. Configuration, snapshot, SDK, pair and ownership checks
remain in force. This does not retry native calls, resolve missing inputs
or qualify decoded geometry.

## Process evidence

The [recorded run](../../../../../../re/automation/Acceptance/PartRecovery/Evidence.json)
used supervisor 2732cf2bd9 and two real offline readers. After the first
pair completed, one test reader was terminated during the compressor
plate. The next worker skipped its partial evidence, held an occupied
third directory and verified the last part. The original and last pairs
passed revalidation on restart with file hashes and write times unchanged.
An invalid manifest stopped at zero checkpoints with one dispatch across
two supervisor invocations.
