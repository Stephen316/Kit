# SOLIDWORKS annular fixed centre and radial display owners

The annular research writer generates the type-17 fixed-centre relation
and the native U1 handles that bind each radius display to its own G1
value in the actual owning sketch. It uses the real shared centre node
and allocated sketch address. The caller can request the radial display
handles in either order and each follows its value's native identity.

The verifier reproduced all 77 bytes of D19's logical block and both
complete U1 handle records. Five discovery controls corroborated 13
logical rows and 14 radial display bindings. The verifier rejected a
seam in place of the centre, a geometrically identical foreign centre,
and a reference to another valid sketch or value.

The generated handles do not construct the parent radial display state.
Display text position, leader and style, profile trim, feature and
configuration ownership, and a complete native save, edit, rebuild and
fresh reopen still require independent verification.

[Physical ranges and verifier](../../../../../re/solidworks/WriterResearch/AnnularBoss/FixedCentre.md) · [Position-only contrast](SolidworksConcentricAnnotationContrast.md)
