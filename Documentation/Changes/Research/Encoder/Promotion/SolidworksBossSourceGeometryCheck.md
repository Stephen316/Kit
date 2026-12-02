# SOLIDWORKS P03 source and derived geometry comparison

Use `VerifySourceGeometry.py` with the full source and candidate SDK JSON in
the same directory as the graph manifest. Pass `--graph-manifest` and the
independently recorded `--graph-manifest-sha256`. The script checks the graph,
projection and archive identity pins before comparing the geometry outside the
design graph domain.

The exact P03 source uses its saved partition. The generated source-order
candidate derives its B-rep from the editable constrained boss. Both full SDK
reads matched six oriented planar faces, six loops, 24 coedges, 12 linear edges
and eight vertices in one closed solid. All six oriented trim cycles agree
up to their starting point, and every edge has two opposite coedges. The
source uses an opposing surface sense on five faces, and the report retains
those raw flags alongside the matching oriented boundary. They measured 8,000 mm³ volume,
2,800 mm² area and centroid `(20, 10, 5)` mm. The exact candidate's existing native
measurement also matches the checked vertex and edge inventory, volume, area
and centroid. Two fresh runs reproduced the report byte for byte and a wrong
manifest pin was refused. This check covers the bounded solid geometry. Whole
native record equivalence and new native lifecycle measurements remain open.

[Verification tool](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/VerifySourceGeometry.py) · [Pinned result](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/P03SourceGeometry.json)
