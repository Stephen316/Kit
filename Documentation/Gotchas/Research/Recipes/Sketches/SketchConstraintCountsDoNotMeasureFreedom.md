# Sketch constraint counts do not measure solver freedom

A recipe can author fixed and derived relations while SOLIDWORKS still reports
an under-constrained sketch. The retired g2 circular pattern capture at
`Captures/sk-circular-pattern/Retired/20261219T182234Z/structure.json` reports
status 2 despite one fixed relation and seven pattern relations. A segment's
constraint list identifies its relations. Use the segment and point status
properties to identify under-constrained entities and read
`ISketch.GetConstrainedStatus` after applying constraints to verify the result.
The return value of `FullyDefineSketch` has no documented status semantics.

[Segment status](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchSegment~Status.html)
[FullyDefineSketch API](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchManager~FullyDefineSketch.html)
