# FreeCAD closed-profile members need a local sketch owner

## Expectation

A closed-profile member identifies geometry in the sketch that declares it.

## Observed behavior

Kit's neutral document validator accepts this field for inspection without checking ownership.
The previous public FreeCAD write could emit two sketches and record a foreign member in a Kit property.
The archive marked the omitted perimeter edge as construction geometry.
The result reported editable sketches as a native transfer.

## Workaround

Inspect the retained operand through Kit interchange JSON.
Check it against the declaring sketch's actual entity roster before correcting the projection.
The [registry guard](../../../Changes/Freecad/FreeCadProfileOwnership.md) refuses the invalid member before staging FreeCAD output.
