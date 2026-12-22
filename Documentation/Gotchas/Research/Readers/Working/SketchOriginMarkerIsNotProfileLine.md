# A native origin peer may look like a line

A strict SOLIDWORKS sketch can expose a non-construction `NativeGeometry`
entity with semantic label `line` even when its typed records bind a point on
the part origin. Treating that label as a profile segment rejects an otherwise
rectangular sketch; dropping the entity based on the label or embedded text
alone risks dropping real geometry.

The marker provenance is not necessarily the typed point record's exact
extent. In the disclosed recovery control, the marker covers `[6435, 6904)`
while the typed point covers `[6425, 6890)`. Bind the candidate to its
source-owned typed point, class-map entries, local component, target feature
and point handle, and report the typed boundaries separately. Hold unresolved
or ambiguous associations. See the
[research candidate](../../../../Changes/Research/Working/SketchExternalReferenceCandidate.md).
