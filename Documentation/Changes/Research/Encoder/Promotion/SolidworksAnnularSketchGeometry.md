# SOLIDWORKS annular sketch geometry

The generation-19000 research writer builds the sketch geometry arrays for
two nested full circles with one fixed shared centre. Call
`write_annular_geometry` with an archive allocator and an `AnnularGeometry`
containing the two centre coordinates and ordered radii in metres.
The constructor assigns the point roles, seam ownership and local arc handles
before emitting the geometry. Both arcs use the same centre slot.

In the native D19 discovery file, the generated block matched all 737 bytes
from the point count to the first value-dimension collection. The verifier
varies the inner radius, outer radius and shared position independently,
reads separate arc objects with a pre-existing class entry and refuses a
crossed seam reference. The strict SDK source read reports 64 further source
items that this geometry proof does not resolve.

Publication of an editable annular Boss requires the value and display
dimensions, contour and trim ownership, feature and configuration bindings,
and independent native lifecycle verification. The existing public writer
admission remains in force.

[Scope, evidence and verifier](../../../../../re/solidworks/WriterResearch/AnnularBoss/SketchGeometry.md) · [Independent public admission audit](SolidworksAnnularHistoryAdmission.md)
