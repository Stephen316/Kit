# Fusion revolve handles change across saved edits

## Expectation

The active body handle or terminal journal state looks like a persistent key for the same solid after each saved angle edit.

## Actual behavior

In the unequal-revolution campaign, both values advance across each saved edit and restoration. The asset and body UUIDs, owner and operation identity, and source-bound face labels persist. Separate designs can reuse the same local face numbers.

## Workaround

Validate each save's current handle and history relationships in that save. Compare identity across saves with the asset, body, operation and source curve ownership keys. Compare outgoing history separately from the solid's persistent identity. See the [revolution identity proof](../../../../../re/Fusion/UnequalAxisReaderProof20261201/README.md).
