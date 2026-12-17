# Constraint rule entailment and invalid cases

An encoded rule can be valid for every point inside the declared bounds. It can also follow from another encoded rule. An isolated in-domain violation is impossible in either case.

For example, the design-study rule `lower_width + 2 < upper_width` implies `lower_width < upper_width`. A search for a point that violates only the latter cannot succeed. The [case generator](../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) records an entailment proof instead of inventing an invalid case. The checker recomputes the proof. Native legality and unencoded relationships still need separate verification.
