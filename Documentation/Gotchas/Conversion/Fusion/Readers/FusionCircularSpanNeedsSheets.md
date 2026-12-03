# A generated Fusion circular span needs separate saved sheets

## Expectation

A complete active cylinder journal appears to supply all the geometry needed to restore an editable two-sided circular extrusion.

## Actual behavior

The strict saved-circular reader also resolves two separate sheet bodies at the selected sketch plane. A saved solid alone does not establish profile or sketch ownership, and an origin-centered cap is wrong for a translated circle.

## Workaround

Construct both sheet records independently from the sketch. Generate cap positions and both rim labels from the requested circle, the physical stations and the feature operation IDs. Validate the complete saved body roster and closed topology before attempting native qualification. See the [source-free snapshot proof](../../../../../re/Fusion/SourceFreeSpanEdit/README.md).
