# Provenance-only changes can remain unresolved

## Expectation

Changing a native sketch identity or source span might appear to require a `different` comparison result.

## Observed behavior

The comparator matches typed fields and references. Native provenance is retained as source evidence. A provenance mismatch withholds `reader_reported_native_sketch_owner` without changing the typed graph. The strict P03 control still has 191 unresolved source issues and therefore returns `unresolved`, direct-comparator exit `3`.

The rejected queue candidate exposed fixture expectations of `different` and a stale issue-path seal. Four historical graph implementations evaluated the same current-decoder inputs without any field or reference differences. This does not establish historical decoder output.

## Workaround

Check ownership observations separately from semantic differences. Preserve the unresolved issue inventory and require the typed graph to remain unchanged for provenance-only mutations. Retain actual geometry and relationship difference cases. The [source-bound repair receipt](../../../Changes/Research/Readers/Comparison/Ownership/NativeSketchComparisonExpectations.json) records the process verification and its limits.
