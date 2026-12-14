# Catalogue repairs do not correct round-trip writers

## Expectation

A standing SOLIDWORKS repair profile can appear to correct every automated reader and writer failure.

## Actual behavior

The catalogue repair profile approves reader adapter modules and saved catalogue evidence.
The reader-writer desktop command runs a different path and did not dispatch those repairs.
The overnight catalogue result retained unresolved decoder coverage after native capture jobs completed.
That result does not establish a failed writer or an approved writer correction contract.

## Workaround

Configure the separate reader-writer correction plan with independently evidenced reader and writer contracts.
Preserve the catalogue repair profile and original receipts.
Require native acceptance before deploying an offline candidate.
See the [correction change](../../../Changes/Research/Encoder/Correction/ReaderWriterFailureCorrection.md).
