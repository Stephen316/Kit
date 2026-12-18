# Sketch-hole radial display diameter copy

A simple hole's radial display has a saved `f950` value that agreed with all retained native diameter estimates. The display also contains other lengths. Agreement in ordinary files cannot establish which value drives the sketch. Changing only the in-memory display copy left the source dimension and circle unchanged during offline replay.

Resolve the display handle's pointer and value-row index to confirm ownership, then follow the selected `sgCircleDim` to its length parameter. Check the stored `f58` value against its owned circle. Hold the source if the display points to another row or if the scalar disagrees with that circle.

[Owned diameter loader evidence and validation](../../../../../Changes/Research/Workers/SolidWorks/Operations/SketchHoleOwnedDiameter.md).
