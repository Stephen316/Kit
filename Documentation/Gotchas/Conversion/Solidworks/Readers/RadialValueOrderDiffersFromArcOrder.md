# Radial value order differs from arc order

The saved G1 value array and the sketch arc array serve different owners.
In an ordinary annular Boss saved with the inner circle created first,
the outer radius still occupies G1 row 0 while its arc moves to slot 1.
The displayed radius handles return to their own G1 row, and each G1
arc handle selects its actual sketch member.

Follow the display-to-G1 and G1-to-arc handles independently. Resolve the
profile's own chain member ID and local slot before promoting a circular
marker to an active closed contour. Matching a radius or using a common
array index can silently attach an edit to the wrong circle.

[Recorded normal and reversed creation order](../../../../../re/solidworks/records/ConcentricSketchOwnership.md)
