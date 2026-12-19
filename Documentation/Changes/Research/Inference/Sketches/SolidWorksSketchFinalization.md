# SOLIDWORKS sketch finalization

The shared capture finalizer leaves fully constrained sketches alone. For an
under-constrained sketch it selects the points and segments the native solver
reports as under-constrained and asks SOLIDWORKS to dimension that selection
from the origin. Automatic geometric relations are disabled. The finalizer
checks the original dimensions' names, values and drive states and requires
the whole sketch to be fully constrained before it closes.

The finalizer names its new dimensions with the `KitFinalize_` prefix.
Measurements retain them. Recipe-authored dimension counts and linear
pattern driver discovery exclude that prefix.

The g2 retired captures record status 2 in nine recipes. The
`sk-circular-pattern` receipt at `20261219T182234Z` records six arc segments,
seven points and eight relations at rejection. The installed interop enum
identifies 2 as under-constrained and 3 as fully constrained.

The C# 5 capture library compiled from all 110 sources. Offline replay
against the base revision gave identical outcomes for 36 retained measurement
reports. Thirty-two passed and four retained their existing rejections.
Fresh native capture must establish that selected-entity dimensioning
closes the affected sketches, preserves measured geometry and lets the
original driving dimensions edit and rebuild. The retained evidence includes
no measurements for the nine rejected recipes.

[FullyDefineSketch API](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchManager~FullyDefineSketch.html)
