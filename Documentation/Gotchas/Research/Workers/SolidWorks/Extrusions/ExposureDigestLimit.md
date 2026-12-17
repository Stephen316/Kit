# Training exposure can exceed the metadata size limit

The first selector replay attempted to hash the complete list of
training exposure tokens as one metadata object. The real exposure
ledger returned 50,836 distinct training-only tokens. The canonical
metadata writer refused the object because it exceeded 1 MiB.

Hash the sorted token digests incrementally instead. The planner records
one digest for the eligible token set and one for the exclusions. Keep the
per-case token list in the selection trace for evidence review.

See the [retained replay](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/ExtrusionCounterexampleSelection.md).
