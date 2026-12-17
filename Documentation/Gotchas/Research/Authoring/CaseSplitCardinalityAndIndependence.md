# Case split cardinality and independence

A small integer domain can contain six variations and two held-outs but not an independent split of that size.

The drawing-sheet draft has domain 1 through 8 and examples 1, 2 and 4. Only 5 and 8 remain eligible before variations. Adding 3 excludes 5 because `5 = 2*3-1`. Adding 6 excludes 5 because `5 = (4+6)/2`. The only additional value is 7. Thus four variations, 1, 2, 4 and 7, leave held-outs 5 and 8. No five-variation split exists under these rules.

The [case generator](../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) searches small integer domains for a smaller split. It does not treat the requested six-variation count as a proof that no independent split exists.
