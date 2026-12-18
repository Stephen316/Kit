# Driven, linked and tolerance sketch dimensions

The standalone SOLIDWORKS catalogue compiles the written `dim-driven`, `dim-linked` and `dim-tolerance` recipes. The driven rectangle binds width and height independently and checks the diagonal's reference state, value and endpoint identities. The linked case uses the native shared-value group for two separate line dimensions; each reopen verifies both links, attachments, driving states and values, and edits the member attached to the origin line. The tolerance case checks a driving line dimension's native symmetric type and both signed tolerance limits. The fixed tolerance recipe has no written parameter edit.

The configured capture C# sources compiled against the installed interop assembly without launching SOLIDWORKS. Offline recipe compilation checked all three baselines and verified distinct expected geometry for both rectangle edits and the linked-length edit. No native construction, solver, shared-value propagation, tolerance readback or reopened result was measured; existing capture gates must hold mismatches. No native acceptance is claimed. Arc-length and ordinate dimensions remain outstanding.

The native link operation reports success as `1`; see [the link status gotcha](../../../../Gotchas/Research/Recipes/Authoring/LinkedDimensionStatus.md).
