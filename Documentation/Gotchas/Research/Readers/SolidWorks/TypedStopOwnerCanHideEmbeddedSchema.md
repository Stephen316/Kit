# A typed-stop owner can hide an embedded schema

## Expectation

A typed-stop group named for a runtime class identifies the missing class layout.

## Actual behavior

On the pinned generation-19000 reader, the `moPartConfiguration_c` owner reaches an embedded `moCustomProperty` row that has no schema. An empty list reads successfully, while a two-row list stops before the first row. The owner name alone does not identify the missing grammar.

## Workaround

Inspect the original exception and active field path, array count and embedded schema as well as the owner and stream-relative offset. Keep an unobserved row layout held rather than admitting the outer class or substituting its XML property values. See [the source-bound investigation](../../../../Changes/Research/Working/FolderBodyAndPropertyStops.md).
