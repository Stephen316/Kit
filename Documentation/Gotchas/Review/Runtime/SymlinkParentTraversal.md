# Preserve symlink and parent traversal semantics

A lexical containment check must not replace the original path with its normalized form before canonical resolution.
If `link` targets `dir/sub`, resolving `link/../input.json` selects `dir/input.json`.
Removing the parent component first instead selects the different `input.json` beside `link`.
Both files can remain inside the permitted root, so final containment alone does not detect this change.

Pass the original path to canonical resolution, then check its resolved result before reading or writing.
The reviewer uses `realpath` for that complete canonical boundary.
Do not model a preliminary lexical result as a complete path-injection barrier.
Three real admission and validation process cases reproduce wrong input selection, wrong output selection and an escape through a linked parent.
All three fail with the old guard and pass with the repair.
See [the revision-bound receipt](../../../Changes/Review/QueueAcceptanceEvidence.json).
