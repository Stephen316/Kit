# SOLIDWORKS annular radius drivers

The generation-19000 research writer emits two G1 length dimensions for a
concentric blind Boss sketch. The two values and driver names come from the
model. Each radius owns a distinct arc handle tied to an actual circle in the
same sketch allocation.

The verifier reproduced all 343 bytes of the D19 value block and checked 14
separate value rows in the pinned #121 correlation ledger. Independent radius
edits changed only their own value. Translating the common centre left the two
values unchanged. The verifier rejected swapped arcs, aliased adjacency
handles, stale scalars, and drivers from a different sketch.

The fixed-centre logical relation, radial display and selection state,
trim and feature bindings, and full native lifecycle remain required before
public writer admission.

[Archive scope, verifier and capture requests](../../../../../re/solidworks/WriterResearch/AnnularBoss/RadialValues.md)
