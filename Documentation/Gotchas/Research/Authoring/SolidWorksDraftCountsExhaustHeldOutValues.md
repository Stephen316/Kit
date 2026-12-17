# SOLIDWORKS draft counts can exhaust held-out values

## Expectation

Each draft can supply eight distinct in-bounds variations and two distinct held-out cases whose numeric values differ from examples and variations and are neither example midpoints nor one-step extrapolations.

## Actual behavior

The [`component-instance` draft](../../../../re/solidworks/RecipeDrafts20261217/Drafts/assembly.draft.json) has only `instance_count` in 1–7 and examples 1, 3, 7. Example exclusions, midpoints and one-step extrapolations leave only 6. `subassembly` has the same problem. The [feasibility audit](../../../../re/solidworks/RecipeDrafts20261217/Cases/CheckFeasibility.py) identifies three further scopes with fixed numeric count controls already used by their examples. Six additional single-integer domains have only six to nine values. The [partial generator](../../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) records their cardinality proofs. Each needs ten distinct values for eight variations and two disjoint held-outs. Thus IDs or duplicated cases cannot provide the requested independence.

## Workaround

Resolve the proposed domains or the independence requirement explicitly before constructing the full corpus. Do not silently widen bounds, relabel numeric controls or treat duplicated cases as independent. The audit does not establish vendor-supported bounds or feasibility of the remaining scopes.
