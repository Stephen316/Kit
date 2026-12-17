# Identical lifetime bytes can belong to distinct jobs

## Expectation

A lifetime SHA-256 can appear sufficient to prevent duplicate failure observations.

## Actual behavior

Separate jobs can have identical serialized lifetime fields.
The legacy host-ladder process probe uses such independent records.
Hash-only deduplication suppresses the second job and misses its required fallback.

## Workaround

Bind each observed failure to its absolute lifetime path and SHA-256 together.
Retain the schedule identity and hash in the fallback receipt.
Verify both independent jobs and repeated observation of one job through the filesystem process probes.
