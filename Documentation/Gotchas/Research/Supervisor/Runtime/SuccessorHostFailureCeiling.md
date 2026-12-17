# Successor host selection retains a global startup ceiling

Expected: sufficient free memory lets a future cohort use the largest affordable worker count.

Observed: `ParallelHostFallback.json` persists a startup-failure ceiling for the entire guard policy directory.
It is not limited to the failed cohort.
Run11's five-worker attachment failure selected three workers for Run12 even though its measured memory admitted five.
The selector correctly chooses the highest affordable rung inside that ceiling.
Feature rejection alone does not lower it.

Workaround: preserve the recorded ceiling until separately controlled native recovery proves startup and attachment on the higher rung.
Do not delete the receipt or silently retry larger hosts.
The current selector has no recovery-promotion API.
A reviewed boundary recovery change must preserve the original failure evidence and bind any promotion to fresh source, host, process-lifetime, and native acceptance receipts.
See the [selection and deployment guide](../../../../../re/automation/Operations/CaptureGuard/SuccessorSelection.md)
and [change entry](../../../../Changes/Research/Operations/PassingSuccessorSelection.md).
