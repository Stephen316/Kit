# Source-free reverse circular ProfilePlane spans

This research constructor generates one untapered circular XY extrusion from an explicitly negative one-sided distance. It preserves one feature-owned signed distance `d1` and one zero taper `d2`. The neutral reader identifies a one-sided feature and returns the signed driver. There are no extra user parameters or second-side bindings.

## Reproduce

Use the repository's pinned Python 3.14 environment and set `PYTHONPATH` to a clean SDK checkout's `src` directory. Run the research CLI against an unused destination.

```text
python -B re/Fusion/SourceFreeSpanEdit/Reverse.py REQUEST.json UNUSED.f3d
python -B -m KitCli decode UNUSED.f3d --output UNUSED.json
python -B re/Fusion/SourceFreeSpanEdit/ReverseLadder.py SDK_CHECKOUT UNUSED_OUTPUT
```

All input coordinates and dimensions are millimeters. The mode is `one_sided_reverse` and the distance must be strictly negative.

```json
{"title":"Reverse cylinder","x_mm":11,"y_mm":-4,"radius_mm":5,"distance_mm":-21,"mode":"one_sided_reverse"}
```

The example places the terminal cap at −21 mm and the sketch-coincident cap at 0 mm. The draft uses the existing negative driver encoding with a false flip flag. The solver receives positive magnitude and independently derives the negative axial station and exact physical mass properties.

## Record rules and verification

The [native circular extent observations](../Reconstruction/CircularSpans/Findings.md) show that reverse direction is recorded as a negative literal. Both captured reverse controls attach direction-zero sketch links to the two physical uses of the rim at the sketch plane, in both history and the saved snapshot. The saved profile and sketch sheets also retain their own selected circle links and planes at Z=0. The archive derives its one live operation from the generated journal. It computes the feature labels from the circle and physical stations, then adds snapshot sketch links only to the uniquely sketch-coincident solid rim's two uses. The [direct-owned allocation](DirectOwned.md) and generated passive root binding still apply.

The [local campaign receipt](ReverseReceipt.json) binds the exact producer and SDK, requested JSON, candidate F3D, decoded JSON and serialized adversaries. Four cases passed exact typed re-emission, strict SDK inspection, JSON round trip, parameter ownership, snapshot roles, material binding, mass and analytic geometry. Two hash-bound API-authored reverse controls matched signed distance, topology, area, volume and bounds. Eight malformed archives with a wrong coincident curve or reciprocal distance driver refused. Four unsupported neutral inputs also refused. The construction read audit recorded installed vocabulary with no source CAD or donor archive reads. The ordinary CLI decoded a separate generated fractional result and refused public conversion before creating the destination.

The archives remain strict read-only. Native evidence still needs control-bracketed open, rebuild, independent signed edit and restoration, exact saves, fresh reopen and effective material and appearance. Passive addresses are experimental and presentation is unmeasured.
