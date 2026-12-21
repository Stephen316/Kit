# Rank unresolved working relationships

Use the existing pinned working-file runner. In terminal `Output/Documents.json`,
inspect `relationship_discovery.ranked` when strict part reads produced
relationship comparisons. Resolve the listed source hashes against the
document entries to inspect profile ids, typed evidence and the exact
hold. The text summary includes each deferred sketch and group sizes.

Groups use the comparison stage and exact recorded reason. Higher distinct
file counts sort first, then stage and reason. Identical bytes count once.
Repeat saves with different hashes can still belong to one part. A common
message can cover different failures. The ranking indicates investigation
priority only. It never schedules a capture, retry or model call.

Publication recomputes groups after checkpoint recovery, rechecks reader,
rule, source and document pins and keeps unusable sources in `unavailable`.
Missing comparisons provide no evidence. Inspect [partial results](../../Gotchas/Research/PartialRelationshipHolds.md)
separately from strict read status. Use the terminal index from the current
attempt. An interrupted resume cannot establish a fresh ranking.

On Windows the working runner read 17 paths with 16 distinct source
hashes. Fresh and resumed runs ranked four groups with counts 8, 4, 2
and 2. Both preserved the two file holds. Nine additional isolated
publication scenarios exercised duplicate inputs, conflicting copies,
changed pins and separate origin and curve holds. These are exposed
research controls and synthetic faults. Native acceptance remains open.
