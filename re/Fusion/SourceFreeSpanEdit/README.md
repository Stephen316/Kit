# Source-free circular ProfilePlane span snapshots

This research constructor generates a Fusion part from explicit millimeter dimensions. It creates an XY full-circle sketch and one untapered, two-sided NewBody extrusion starting on the profile plane. Each side owns a separate positive distance and zero taper. The implementation uses new author IDs and creates the history, saved snapshot, material references and archive from the specified circle and its independently controlled depths. It reads no source CAD file, donor records or stored snapshot.

The public SDK and ordinary CLI can inspect generated candidates with their read-only qualification. Public conversion still refuses. No Fusion application ran, and vendor loadability, application usability, live driving edits and presentation remain unmeasured.

## Reproduce

Use the repository's pinned Python 3.14 environment. Set `PYTHONPATH` to the clean SDK checkout's `src` directory. Run the research CLI against an unused destination.

```text
python -B re/Fusion/SourceFreeSpanEdit/Generate.py REQUEST.json UNUSED.f3d
python -B -m KitCli decode UNUSED.f3d --output UNUSED.json
python -B re/Fusion/SourceFreeSpanEdit/RunLadder.py SDK_CHECKOUT UNUSED_OUTPUT
```

The request has one title and five numeric millimeter fields. This example uses a translated circle and two unequal distances.

```json
{"title":"Circular span","x_mm":11,"y_mm":-4,"radius_mm":5,"along_mm":21,"against_mm":13}
```

The envelope covers positive radius, unequal positive side distances and finite XY center coordinates that the underlying solver can represent. Equal sides, either start offset, taper, non-XY placement, multiple circles and additional features remain outside this increment. Fresh author UUIDs and the production journal clock make runs semantically reproducible. Exact archive hashes bind the retained run.

## Record rules and evidence

- The existing [circular extent findings](../Reconstruction/CircularSpans/Findings.md) show that both far circular edges use the native feature label `-1` for two active operations. The generic constructor initially emits the lower rim with the sketch-derived negative label. The research writer locates both circular edge carriers at the requested cap stations, requires one existing tag at each station with the expected initial operation and label, then rewrites only the lower physical rim tag. It also regenerates the cap origins around the requested circle and places the unbounded side carrier on the profile plane. There is no captured offset or fixed tag lookup table.
- The [snapshot correspondence rules](../DecodedPromotion20261127/DualAdmissionSnapshots/Rules.md) document separate physical solid, selected profile region and sketch sheet ownership and directions for the two sheet edges and coedges. The constructor places the solid between `-against_mm` and `along_mm`, builds both independent sheets at Z=0, derives ownership from the newly assembled topology, and binds each cache and the sketch body ID through its generated object. The first and second operation IDs come from the side surface's actual freshly built journal labels. Re-reading the archive independently resolves all three classes of owner and verifies the reciprocal serializer and cache scope.
- The passive address values are experimental zeroes. The [saved cuboid zero-address contrast](../SavedCuboidSnapshot/SnapshotAddressContrast.md) observed regeneration of addresses during native opens and saves of an existing cuboid owner graph. That result does not qualify zero addresses for a generated circular archive. Fresh native measurements must exercise this field, owner order and feature edit/save behavior.
- Exact cylinder area, volume, centroid and all six origin-frame inertia terms are computed from the request. The generic approximate cylinder cache originally shifted the translated centroid by approximately 0.00000043 cm. The new cache agrees with the strict rotational-mass validator and independent analytic bounds, mass and center checks.

## Verification

The [retained receipt](Receipt.json) binds the SDK checkout, Python executable, four research programs and each exact candidate, neutral JSON and counterexample digest. Both discovery and all four held-out combinations passed the full typed archive round trip, ordinary strict SDK read, neutral JSON round trip, reciprocal parameter and saved-root checks, topology, bounds, area, volume, center and complete inertia checks. All twelve serialized counterexamples with a displaced live cap or wrong saved physical rim label refused. Five invalid neutral inputs also refused.

The read audit ran during each constructor call. It recorded nine installed schema and vocabulary resources, including the exact `NativeClasses.xz` vocabulary. No CAD or captured archive file was opened. The first audit attempt had an overly broad compressed-file rejection that rejected this declared schema catalogue before construction. The final audit permits that exact installed catalogue path, retains the denial for all other compressed inputs and records the resource hashes.

A separate process generated and strictly decoded the short-along held-out case. Ordinary CLI conversion reported `UnqualifiedGeometry records are not conversion-ready` before creating its destination. These checks cover source-free offline preparation and semantic inspection. The missing next measurements are fresh-process control and candidate open, rebuild, independent along/against edit and restoration, exact new saves, fresh reopen and effective material/appearance checks on the actual candidate hashes.
