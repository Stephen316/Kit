# Midplane and two authored directions

A midplane extrusion creates geometry on both sides of the sketch plane.
SOLIDWORKS encodes it with first end type 6 and SingleEnd set to 1. A
controlled two-direction blind extrusion encodes SingleEnd as 0 and
retains two distinct live depth owners. The authored direction state
comes from the saved switch and owners. Body symmetry cannot determine
which state the user authored.

See the [retained direction comparison](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/BossDirectionState.md).
