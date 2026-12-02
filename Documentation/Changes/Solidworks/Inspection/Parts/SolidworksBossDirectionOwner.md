# Link the SOLIDWORKS boss direction to its sketch

For a verified first rectangular blind boss, the reader links the native
`N_Axis` selection to the sketch that owns the extrusion profile. The selection
path uses the sketch identifier. The native selection query, subelement name
and archive provenance remain available to callers.

The source and generated P03 files use the same sketch display name and
different native sketch identifiers. Each resolved feature identifies its own
sketch numerically. A display name cannot serve as that reference.
See the [native direction records](../../../../../re/solidworks/WriterResearch/MetadataWriters.md).
[Sketch identity gotcha](../../../../Gotchas/Conversion/Solidworks/Readers/AxisSelectionNeedsSketchIdentity.md)

The strict SDK regression checks that both the full and design-only reads of
the exact generated P03 candidate resolve the selector to its actual sketch.
Forty full and design-only comparisons preserved the scope of the change and
the P04 controls. The pinned P03 intent comparison no longer reports an
unresolved direction target. The target intent still lacks a separate
selection entry, so the overall reference difference count stays at 65.
