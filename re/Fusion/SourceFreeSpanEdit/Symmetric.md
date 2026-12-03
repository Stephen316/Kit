# Source-free symmetric circular ProfilePlane spans

The research constructor generates one untapered circular XY extrusion with either symmetric total distance or symmetric distance per side. Both modes retain one owned distance `d1` and one shared zero taper `d2`, with no invented user parameter or second independent distance. The candidate uses strict read-only inspection until native qualification.

## Reproduce

Use the repository's pinned Python 3.14 environment and set `PYTHONPATH` to a clean SDK checkout's `src` directory. Run the research CLI against an unused destination.

```text
python -B re/Fusion/SourceFreeSpanEdit/Symmetric.py REQUEST.json UNUSED.f3d
python -B -m KitCli decode UNUSED.f3d --output UNUSED.json
python -B re/Fusion/SourceFreeSpanEdit/SymmetricLadder.py SDK_CHECKOUT UNUSED_OUTPUT
```

All dimensions are millimeters. The mode is `symmetric_full` for total distance or `symmetric_half` for per-side distance.

```json
{"title":"Symmetric cylinder","x_mm":11,"y_mm":-4,"radius_mm":5,"distance_mm":21,"mode":"symmetric_full"}
```

This total-distance request places physical caps at ±10.5 mm. The same distance in per-side mode places them at ±21 mm. The literal remains 21 mm in both modes. The builder adapts the per-side request to the existing full span solid solver while emitting the per-side literal in both reciprocal native value fields. Nonpositive dimensions, nonfinite values, other modes, additional features and non-XY placements are outside this bounded request.

## Record rules and verification

The [native circular extent observations](../Reconstruction/CircularSpans/Findings.md) identify direction code 3, measurement codes 1 and 2, the shared taper, two owned physical operations and far-rim tag `-1`. Both symmetric variants use [direct-owned allocation](DirectOwned.md), regenerate the two cap stations and exact cylinder mass, and reuse the audited two-operation history and independent three-root snapshot rules. Both saved sheets retain their own sketch link at Z=0. Passive address zeroes remain experimental for this generated circular archive.

The [local campaign receipt](SymmetricReceipt.json) binds the exact producer and SDK, requested JSON, candidate F3D, decoded JSON and serialized adversaries. Five cases passed typed re-emission, strict SDK read-only inspection, geometry, material ownership, full mass, neutral JSON round trip and allocation checks. Three independently API-authored exact-hash controls matched the generated mode, driver, topology, volume, area and bounds offline. Ten mutated F3D archives refused after an isolated measurement-code inversion or reciprocal binding error. Four invalid neutral requests refused. Construction read auditing allowed the installed vocabulary and reported its hashes, with no source CAD or donor archive reads.

A native application must measure the exact bytes with healthy controls, including opening before and after rebuild, one independent driving edit, restoration, both saves, fresh reopen and effective material and appearance. Native passive-address regeneration and presentation remain unmeasured.
