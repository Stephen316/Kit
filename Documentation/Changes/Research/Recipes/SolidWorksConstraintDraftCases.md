# Constraint-aware SOLIDWORKS draft cases

The [case generator](../../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) reads optional family constraint files and validates their restricted expressions. It proposes constrained control sweeps, corners, discrete coverage, independent held-outs, and annotated invalid cases. It records reduced integer sweep counts when a split is found. The checker validates the generated subset and its input hashes.

The integrated 35-family run covers 325 draft scopes. It generates 298 provisional sets and proves 27 scopes blocked. No scopes are unresolved. Each block has a machine-checked proof. Small integer sweeps can shrink when the requested count conflicts with independence. The generator preserves constraint notes, validates source pointers and records proofs for rules that cannot be violated in isolation. The [entailment gotcha](../../../Gotchas/Research/Authoring/ConstraintRuleEntailmentAndInvalidCases.md) explains that case.

Search is bounded and may leave feasible scopes unresolved. Constraint files do not establish native legality. The requested small-domain count can conflict with the independence rule, as shown in the [case split gotcha](../../../Gotchas/Research/Authoring/CaseSplitCardinalityAndIndependence.md).

Two runs without constraint files and two runs with synthetic constraint fixtures produced byte-identical output directories. The partial checker passed for 109 and 113 provisional scopes respectively. A parenthesized expression was rejected with a file, scope, and expression diagnostic. No local test suite or CAD execution was run.

Two complete runs with all constraint files produced byte-identical output directories. The default independence checker passed for 298 provisional and 27 blocked scopes. Nonlinear relationships and native behavior remain unverified.
