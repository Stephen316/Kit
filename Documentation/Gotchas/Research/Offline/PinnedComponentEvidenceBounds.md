# Component histories exceed one combined evidence traversal

## Expectation

A pinned assembly read preserves linked component histories within the existing publication limits.

## Observed behavior

Loading component documents in `Engine Assy KF EDIT 2.SLDASM` exceeded the receipt traversal limit of one million entries.
The reader refused publication and removed its private staging directory.
Filtering mesh arrays alone did not bound the combined component feature histories.

## Resolution

Keep full component documents in `document.json`.
Account for each linked document with its whole-document digest, separate evidence counts, and complete unresolved list.
Run the bounded evidence traversal separately for the assembly root and each linked document.
Declare the root count scope explicitly.
Retain the existing document, receipt, source, and batch byte limits.

See [pinned component accounting](../../../Changes/Research/Readers/Assembly/PinnedComponentLinks.md).
