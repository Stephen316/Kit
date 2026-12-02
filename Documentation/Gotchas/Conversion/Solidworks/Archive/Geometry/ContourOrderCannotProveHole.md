# Stored contour order cannot prove an annular hole

The D19 annular sketch stores its two chains in member order 2 then 1.
The independently authored D20 disjoint-circle sketch uses the same
member order, although neither circle bounds a hole.

Resolve each chain to its actual sketch arc and compare the radius,
shared centre and enclosing region before treating a contour as a
hole. Keep the observed chain order separate from the rule for region
ownership.

[Typed contour proof](../../../../../Changes/Research/Encoder/Promotion/SolidworksAnnularContourOwnership.md)
