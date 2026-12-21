# A projected face can change without a new parent

Both block caps belong to the same extrusion. A named-parent switch
requires two different feature names and cannot detect a numeric normal
change. Matching ancestry therefore leaves the selected face unresolved.

Use the [cap comparison](../../Changes/Research/ProjectionCapContrast.md).
Keep Reverse fixed. Compare each saved face to both local caps and
recompute wire distances from endpoints. In the offline replay a copied
upper-cap comparison flag survived changing the requested face. Endpoint
recalculation caught the stale evidence. No native cause is inferred.
