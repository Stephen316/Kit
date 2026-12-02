# Saved chooser diagonals can differ by one bit

A native chooser can save a bounding diagonal one binary64 bit away from
a general norm routine. The disclosed D21 walls with marks 3, 7 and 8
expose the difference and the two operations agree on other cases.
Native box enumeration also changed between authoring and reopen.
Bind the observed bounds to wall mark and centre before comparing values.
The current comparison does not fix a general operation order when all
three extents differ. Keep that distinction visible when testing any
additional controls.
[Chooser bounds evidence](../../../../re/solidworks/WriterResearch/AnnularBoss/PrimaryChooser.md).
