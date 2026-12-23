# A centroid alone does not measure extrusion direction

The retained extrusion campaigns bind native mass centroids to saved source
hashes, but their ground-truth rows do not measure the sketch-plane origin or
normal. A named front plane or a plane decoded by the candidate is not an
independent measured plane. A centroid cannot independently determine which
side of an unmeasured plane contains the solid.

Hold the direction comparison, including negative hypotheses, until the native
measurement records the plane's world origin and normal along with centroid or
bounds and healthy controls. See the
[source-owned direction experiment](../../../../Changes/Research/Working/SourceOwnedExtrusionDirection.md).
