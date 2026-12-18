# SOLIDWORKS up-to-plane actual extent

`UpToPlaneExtent.Extract(raw, native_object_id)` derives the distance between the placed sketch and the selected local datum for a bounded up-to-plane boss. `Project(path, source_sha256, native_object_id)` pins the same observation to a working source. The result retains the absent authored `depth_m` and returns a separate derived `extent_m`, `extent_mm`, and forward axial interval. It includes the source profile, its cap producer and placement spans, and the typed end reference. [Selected datum reader](UpToPlaneReference.md).

The bounded walk reaches the exact preceding `moProfileFeature_c` and its closed local circle. It bounds the saved profile kernel packet through its signed length, keeps archive map positions through the four projected edge records, and verifies that the edge and face occurrences bind to the same local `moExtrusion_c` producer. The profile's `pd_f78` path resolves the embedded `moCompRefPlane_c` and `moFaceRefPlnData_c`. Its `pd_ff0` pose must agree with the oriented support plane after applying the optional `pd_fe8` change of chart. The target must be ahead of the sketch and parallel. The ray from the sketch origin along its positive normal intersects the target at the reported distance. [Face and sketch chart gotcha](../../../../../Gotchas/Research/Supervisor/CaptureGuard/UpToPlaneSupportAndSketchAxesCanDiffer.md).

The matching `sldmodu.dll` build is `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`. The loader path from the `moProfileFeature_c` serializer at `0x4bb1b0b0` reads its support at `0x4bb1bdc6`, its main transform at `0x4bb1be34`, and the separately gated auxiliary transform at `0x4bb1bf45`. The `moICE_c` serializer at `0x4bb10930` restores the end specification at feature member `0x818`.

The two pinned SDKs matched 42 retained native saves across six disjoint training cases, with four cases reserved for challenge. The typed sketch start and normal agreed with native reopen transforms in XY, YZ, and XZ. The derived 20 or 30 mm extent independently matched both signed body bounds and the added native volume divided by the reopened circular profile area. The maximum difference was below `1.5e-14` mm. The replay held 16 ordinary and midplane contrast saves, wrong source and producer pins, and synthetic coincident, backward, and nonparallel targets. The working reader held a separately altered source sketch transform as well. The 176 exposure tokens were exclusively training-owned.

- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `ecef245fda308801638d11a6058a204a4f51f9210d0d07e7f7e13ff2a082133d`.
- Frozen reader `4a5b2156bb94a93b696080f55a1436f877cd62a3` proof SHA-256 `71668b24710df4f22a218e645105af7c72d9329f34bcfb2f337cf3122cf9ccec`.

Qualification across independently retargeted datum identities, tilted targets, other profile and support families, and target CAD acceptance are open. This task made no vendor calls.

RunSolidWorks.py reports a derived up-to-plane extent in Results.txt
and attaches `solidworks.research_plane_extent` to the timeline owner.
The support, profile and end reference must agree. The derived length
does not populate the absent driving depth. At 14c8c8b601 four real
controls returned 20, 30, 20 and 20 mm with no authored depth.

The full learning runner at cf28b4aafb matched four thin boss checkpoints
using their native ExtruThin identity. The four results remain held for
independent qualification.
