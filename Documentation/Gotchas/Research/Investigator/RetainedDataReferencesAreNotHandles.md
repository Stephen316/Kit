# Retained data references are not handles

The pinned owner-trace producer can return a nonselectable data-reference row without a handle. The initial retained adapter filtered all such rows, while preserving the original candidate count and a false truncation flag. An authenticated nonempty result could therefore appear empty.

The adapter preserves bounded target-relative offsets with an explicit nonselectable marker. It counts unrecognized omitted rows and sets truncation when any row is omitted. It never turns a data reference into a selectable procedure or class handle.

The process regression covers a preserved nonselectable reference and an explicitly omitted unknown row. See the [revision-bound record](../../../../re/automation/Investigator/RetainedAcceptance.json). These rows remain partial static evidence.
