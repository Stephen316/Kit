# Sketch-hole root bounds and stream bounds

The first indexed sketch after a `moSketchHole` is its nested profile. The end specification follows that profile in the same graph root. In a terminal-hole file the end specification happens to precede a 12-byte hole trailer and the 4-byte resolved-stream trailer. Using the stream trailer to locate the end object therefore limits the decoder to hole roots at the end of the graph.

Parse the hole root and follow its typed `f818` pointer. Use the root's return position to check the next root tag or the stream trailer, according to the graph count. Check and preserve the face parser's real class and object allocation positions because later references use the enclosing map.

[Direct graph ownership and replay evidence](../../../../../Changes/Research/Workers/SolidWorks/Operations/SketchHoleGraphOwnership.md).
