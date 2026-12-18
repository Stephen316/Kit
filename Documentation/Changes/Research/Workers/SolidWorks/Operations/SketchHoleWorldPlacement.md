# SOLIDWORKS sketch-hole world placement

`SketchHoleWorldPlacement.Extract(raw, native_object_id)` returns `center_world_mm` at the hole opening, `axis_world` directed into the material, and the outward `normal_world`. It also returns the origin, the two in-plane directions, the native and semantic hole and sketch identities, and serialized placement provenance. The source-pinned `Project(path, source_sha256, native_object_id)` wrapper returns a provisional observation or an explicit hold.

The reader gets the local center from the actual circle's center operand in the hole's typed sketch. The same source must contain the typed local support face and its matching profile. The support wrapper stores the world-to-sketch pose. The attached profile repeats that pose immediately after its support record. Both poses must agree and the auxiliary profile transform must be absent. The reader inverts a unit-scale, right-handed rigid pose, checks its origin and normal against the support, and maps the circle center into world coordinates. It uses the native `moEndSpec_c.f8c` forward direction in the bounded simple-hole branch to assign the inward axis. Other end directions and transformed or conflicting support branches remain held.

## Loader evidence

In `sldmodu.dll` build `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, `moFaceRefPlnData_c` serializer `0x4c26e7c0` calls slot `0x150` at `0x4c26e7e1`. The slot resolves to `0x4c278930`. The store branch writes the plane root at `0x4c2789a0`, the normal at `0x4c2789b6` and the `f20` transform at `0x4c2789c3`. The accompanying `sldmgu.dll` SHA-256 `3b82cfcaa13f099fca4f9741acbb11479dab7a6f20656052d5a750e61c6fee1e` exposes `mgXform_c` save/restore at `0x31e13ce0` and `0x31e131d0`. Its point application at `0x31f198be`–`0x31f19915` uses a matrix column for each output coordinate. In the retained files, the omitted basis denotes identity and the translation is `(0,0,-0.01)` m. Its inverse maps the local center `(10,10)` mm to `(10,10,10)` mm. The actual support and profile pose boundaries are discovered from their source record boundaries.

## Verification

Replayed 40 previously reopened archives from eight disjoint training-owned cases and 128 evidence tokens. Six cases challenged the same rule after the first two cases. Both pinned SDKs matched the native measured center and the native world-to-sketch transform on 32 blind and eight through-all sources. Independently deriving the bore direction from the saved body volume, centroid and bounds agreed with `(0,0,-1)` within `1.25e-13`. Wrong source/owner pins, conflicting duplicate poses, auxiliary poses and nonunit scale were refused. A synthetic explicit 90-degree rotation exercised the inverse matrix order. Retained native controls covered a positive-Z support with an implicit identity basis. Other native orientations still need independent qualification.

- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `85b11c73fa456272361dca3a3ff872124a670bf183cbc3e0703c76d1ab4178f0`.
- Frozen reader proof SHA-256 `24fc0927cfabf7216605bf99ec911e49f558bb518dc61c2d8b97a530c225bf78`.

Registry publication and target CAD acceptance are open. This task made no vendor calls.

[Typed hole sketch visitor](../../../Holes/TypedHoleSupportReference.md), [owned diameter](SketchHoleOwnedDiameter.md), and [sketch-to-world transform direction](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Sketches/SketchHoleModelToSketchPlacement.md).

Run RunSolidWorks.py on a supported simple-hole part and inspect
`solidworks.research_simple_hole.placement` in the feature timeline.
The center uses model millimetres and the unit bore axis points into material.
A placement hold preserves independently decoded dimensions. These fields
remain provisional. Fresh and resumed reads at 2fa209e202 recovered the
same center and axis for blind and through-all controls. Both retained the
SDK text-property warning.
