# Constraint-aware SOLIDWORKS draft cases

The [case generator](../../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) reads optional family constraint files and validates their restricted expressions. It proposes constrained control sweeps, corners, discrete coverage, independent held-outs, and annotated invalid cases. It records reduced integer sweep counts when a split is found. The checker validates the generated subset and its input hashes.

Search is bounded and may leave feasible scopes unresolved. Constraint files do not establish native legality. The requested small-domain count can conflict with the independence rule, as shown in the [case split gotcha](../../../Gotchas/Research/CaseSplitCardinalityAndIndependence.md).

Two runs without constraint files and two runs with synthetic constraint fixtures produced byte-identical output directories. The partial checker passed for 109 and 113 provisional scopes respectively. A parenthesized expression was rejected with a file, scope, and expression diagnostic. No local test suite or CAD execution was run.
