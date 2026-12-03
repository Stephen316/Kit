# Re-encode an unchanged saved Fusion cuboid

`convert.adapters.Fusion.ReencodeCuboid(source, destination)` accepts two `pathlib.Path` values and returns the SHA-256 digest of the newly written `.f3d`. Use a new destination in an existing directory.

```python
from pathlib import Path
from convert.adapters.Fusion import ReencodeCuboid

print(ReencodeCuboid(Path("Edited.f3d"), Path("Reencoded.f3d")))
```

The supported native profile has one axis-aligned XY rectangle with a fixed corner, two driving sketch dimensions, and a single positive, one-sided, zero-taper solid extrusion. The codec verifies the complete native sketch, feature and snapshot ownership, re-encodes the source model, and compares the full typed readback before publishing. Named PNG previews are validated, preserved from the same document, and kept separate from modeling records. Additional image parts, external material resources, face appearance overrides, opaque payload fields, meshes, Form bodies, and redirects are refused. Assembly, drawing, and arbitrary vendor-save support are outside this profile.

Both saves of the initial Kit-authored box retain 264 typed entity records across three segments. Binary output differs from Autodesk's archive. Exactly three member payloads change, namely the typed material package, B-rep history and B-rep snapshot. The complete native model and strict feature and geometry projection agree after re-encoding. A second emission produces the same bytes. This API re-encodes an unchanged native document. It accepts neither a mutable record model nor a modified Kit JSON document. The ordinary `kit convert` path retains its portable qualification policy.

| State read from Fusion | Re-encoded F3D SHA-256 | Native height edit and restored height |
| --- | --- | --- |
| Edited, 25 mm | `1c464127944d06370c3cdf7cf29d87549351b4ac72bd5a83b154963f5d7e4b6e` | 25 → 31 → 25 mm |
| Restored, 20 mm | `65b6a038466c188c772475270c7aa51057545eb31c194251aa11ad59e2d1dff2` | 20 → 25 → 20 mm |
| Independently Fusion-authored holdout, 31.4 mm | `49c9cb0fd3457330120b3114c414ebf2e50cbb3ae88a94e975a5052ef744bb87` | 31.4 → 39.1 → 31.4 mm |

Both exact candidates from the Kit-authored box opened, rebuilt, accepted a driving height edit and a restore, and freshly reopened both resulting saves between healthy independent controls in Fusion 2706.1.17. The retained report binds eight distinct processes to their exact outputs. The API returns a digest for further exact verification. It supplies no per-file native acceptance flags for other inputs. [Native smoke report](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/Publication/NativeCuboidRoundtrip/NativeSmoke.json)

The independently Fusion-authored steel holdout measures 43.7 × 12.9 × 31.4 mm and uses `kitHeight` to drive the extrusion. Its full typed model and both source previews were preserved. In five distinct Fusion 2706.1.17 processes, controls passed before and after the re-encoded candidate opened, rebuilt, and accepted the height edit and restore. The fresh edited reopen retained 39.1 mm and 22.041843 cm³. The fresh restored reopen retained 31.4 mm and 17.701122 cm³. The maintained SDK integration reproduces the exact output from the pre-existing source. [Source provenance](../../../../../re/Fusion/SavedCuboidRoundTrip/Corpus/Evidence/HoldoutControl.json) [Independent native report](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/Publication/NativeCuboidRoundtrip/IndependentHoldout.json)
