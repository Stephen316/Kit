# Linked trim records in the four saved concentric Boss parts

The exact #121 SDK linked reader completes all four frozen SOLIDWORKS
34.4.1.1011 discovery and held-out saves when its private resolved registry
receives three schema 1 class wrappers. The unchanged reader refuses the
surface. Admitting the surface reaches the right segment. Admitting the right
segment reaches the left segment. Adding the left segment completes the
stream with no missing or provisional schemas. The experiment changes only
the probe process's registry and reads the four archives named by
`AnnularSdkClassification.json` SHA-256
`69ac33d955cbb2e683bcbf1f86c0c5f24cbb0050a81f9715a871b5553b3770d6`.

## Physical layouts

The [historical serializer definitions](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/tooling/sw2026/serial/defs/ResolvedRefs.py#L253)
identify the modern entity base, the single-surface leaf and the double-edge
leaf. [Existing SDK bases](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/src/convert/adapters/solidworks/Archive/Bodies/Layouts/Resolved/ReferenceFields.py)
already decode the two referenced objects below for this archive generation.
The [exact saved-build source checkpoint](SavedBodyLoaderProbe.md#sketch-block-inherited-scene-state)
pins the surface virtual slot and its signed `+0x38` field independently.

| Class schema 1 | Reusable fields |
| --- | --- |
| `moSimpleSurfIdRep_c` | `Base er.FUN_4bbaa6a0`, which uses `er.FUN_4bba8790` and signed `f38` |
| `moSegmRightTrimEdgeIdRep_c` and `moSegmLeftTrimEdgeIdRep_c` | `Base er.FUN_4bba8790`, signed `f38`, signed `f3c` |
| Embedded `moEntityIdRep_c` | `f08` is the current profile object reference. `f10` is one typed `moFR_c`. Its `f08` is the exact shared `moExtObject_c`, followed by the existing `moFRData_c`. |

The surface `f38` is zero throughout the four inputs. Each edge `f38` is its
stored trim-edge identifier and each edge `f3c` is zero. This does not assign
general meaning or legal-domain limits to the zero values. Discovery contains
right/2, right/1, left/2. Holdout contains right/2, left/1, right/1. Neither a
unique ID set nor a fixed position identifies the two separately authored
circle elements.

| Case | Surface span | Three segment spans together | Terminal Boss span | Complete stream size and map |
| --- | --- | --- | --- | --- |
| Discovery source | `[11227, 11411)` | `[11413, 11544)` | `[11548, 14549)` | 14553 bytes, map 289 |
| Discovery final restored | `[11227, 11629)` | `[11631, 11762)` | `[11766, 14767)` | 14771 bytes, map 289 |
| Holdout source | `[10650, 10834)` | `[10836, 10967)` | `[10971, 13972)` | 13976 bytes, map 271 |
| Holdout final restored | `[10650, 11048)` | `[11050, 11181)` | `[11185, 14186)` | 14190 bytes, map 271 |

The longer final-restored surface spans include the longer first file-owner
allocation reached through the surface's `moFR_c`. The two-byte count before
the surface is one. The two-byte count before the segment array is three.
The compact `ReadTrimSurface` and `ReadContourEdge` consume the same contour
boundaries when seeded from the stopped linked map. The
[warm rectangular control](SavedBodyOwnershipEvidence.md#exact-source-and-narrow-read-boundaries)
uses one surface and four segments. The compact rectangle wrappers have other
material differences. The annular inline sketch reaches an `sgArcHandle`
allocation at offset 6019, and the annular Boss chooser reports five face
entities where the rectangle wrapper requires six. The linked route admits
the existing typed owners without changing those rectangle guards.

## Source association

The ordinary resolved profile is native ID 26, archive object 176. Its
`pd_f128/items/0/o` and `pd_f148/items/*/o` retain the actual trim nodes.
Every trim links back to that same profile object. Each trim has its own
`moFR_c`, whose `moFRData_c.f00` equals 26 and whose file pointer aliases the
same allocated object. The stored reference time agrees with the surface
time within each save. The profile's `pd_f80` is `sgSketch` object 178. Its
two retained sketch chains and the preview/trim wrappers have separate
owners.

`ConcentricBoss` is native feature 34, object 248 on discovery and 230 on
holdout. Its `f60/list/items/0/o` aliases the profile and
`f528/items/0/o` aliases the active configuration's actual `moAtom_c`
object 58, native atom ID 101. The verifier checks these by object identity.
Full stream closure establishes structural source ownership for the four
inputs. The published SDK's registry admission, neutral editability, and
writer/lifecycle qualification have separate prerequisites.

## Reproduce the private comparison

Use the pinned #121 checkout at
`9e622542ab662366a47eb45f7b4761c2e5682694`. The task's retained private
`ProbeAnnularTrimReader.py` and audit are under
`.rescratch/SwarmAnnularSdkIndependent20261201` on the research host.

```powershell
python -B <scratch>/ProbeAnnularTrimReader.py --reader <exact-PR-121-checkout> --audit <scratch>/AnnularSdkClassification.json
```

Independent runs reproduced the Windows receipt `AnnularTrimReaderProbe03.json`
SHA-256 `4ccadd29cfd72e8202dda69fcbbfec7f407fef473d05c996600fabc25da7a466`.
The receipt retains the original refusal, three gated registry runs, and the
compact-vs-linked record comparisons. No runtime or writer was exercised.
