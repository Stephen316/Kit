# Fusion expression length changes move segment entries

## Expectation

An edit to a literal driving expression affects its value and reciprocal binding, while the existing segment positions remain valid.

## Actual behavior

A longer or shorter serialized expression moves records in the same segment. Existing primary and continuation metadata can then point to the former locations, including locations for unaffected objects.

## Workaround

Rebuild both offset tables from the emitted typed segment. Compare the unrelated segment metadata and require a complete typed reread. See the [circular distance edit reproduction procedure](../../../../../re/Fusion/SpanDistanceEdit/README.md).
