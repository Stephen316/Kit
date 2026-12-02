# SOLIDWORKS Origin support owner

The SOLIDWORKS SDK reader now includes the system `Origin` feature's saved
principal datum in `feature_timeline[].input_feature_ids` for the typed terminal
rectangular boss profile. The provenance span points to the four-byte datum
reference in the selected `ResolvedFeatures` stream. Full and design-only reads
publish the same dependency. The authored sketch keeps its separate
`support_plane_id`.

The reader publishes the link only when the typed Origin record owns the span,
the referenced principal plane is unique and the datum precedes the origin in
its timeline. Other profile families keep their existing behavior.

Verification used the exact source-order candidate, six P01 parts, eight P03
parts and eleven P04 parts in both SDK modes. Only the exact candidate and P03
parts gained the dependency. In the P03 YZ part `Origin` references Front Plane
while `RectangleSketch` still uses Right Plane. Redirecting the native word to
Right Plane or to an absent ID withheld the provenance span and dependency.
The current graph comparison still reports unresolved native record differences.

[Adapter guide](../../../../Reference/Adapters/Solidworks.md)
