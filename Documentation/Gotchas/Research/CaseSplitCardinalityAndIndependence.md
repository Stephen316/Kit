# Case split cardinality and independence

A small integer domain may contain enough values for the requested number of variations and held-outs, but not an independent split of that size.

The drawing-sheet draft has domain 1 through 8 and example values 1, 2, and 4. With midpoint and one-step-extrapolation exclusions, only 5 and 8 are eligible held-out values before variations. Six distinct variations would have to use every other value: 1, 2, 3, 4, 6, and 7. Then 5 is the midpoint of 4 and 6, and 8 is `2*7-6`. Neither held-out value remains independent.

Three variations using 1, 2, and 4 leave 5 and 8 independent. Thus the requested six-variation count and the independence rule conflict, although a smaller independent split exists. The [case generator](../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) leaves an unsuccessful bounded search unresolved rather than claiming that the scope is blocked. Choose an explicitly smaller count or a different independence rule before treating this example as complete.
