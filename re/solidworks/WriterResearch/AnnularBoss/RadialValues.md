# Ordinary annular Boss radius values

`write_annular_sketch_values` emits the
[annular geometry arrays](SketchGeometry.md) followed by the two G1 radius
values. Each driver targets the actual outer or inner arc node in the input
sketch and supplies its parameter name. Closed arcs with coincident coordinates
from a different sketch are different owners. The bounded branch requires the
outer arc first and the inner arc second, matching D19. The evidence supports
two radius drivers here. The diameter control distinguishes the native kind
without extending this emitter to mixed radius and diameter inputs.

| Wire owner | Derivation |
| --- | --- |
| `sgSketch.dims.val_g1` | The count and row order follow the two local drivers and their arcs |
| `sgCircleDim.f50` | The shared document allocator assigns one persistent identity per actual value node, independently of archive object allocation |
| `sgCircleDim.f28` | Each row allocates its own schema-one `moLengthParameter_c` and name node through the existing dimension and length encoding primitives |
| `moLengthParameter_c.f58` | The distance between the actual local centre and seam supplies the value in metres, under the neutral model's radius consistency check |
| `sgCircleDim.h1` | A fresh `sgArcHandle` points at the corresponding local arc array slot. Its target matches the seam adjacency target and its archive object is distinct |
| `sgCircleDim.h2` | The ordinary inactive second operand has its own `sgEntHandle` with extended invalid entity index `-2` |
| Remaining fixed fields | Radius kind 3, ordinary active value flags, no override or alternate name, empty group fields and the local positive X reference direction use the bounded ordinary radius rules |

This composes existing `WriteDimBase`, length-node construction and compact
archive allocation with the documented radius mechanics from
[#121's single-circle Boss](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/SdkCircleBoss2026.md)
and [radial engine ledger](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/RadialStyleAndEngine2026.md).
The constructor consumes no capture data or replay program. Each emitted
value has a typed parameter and a typed arc owner for later display binding.

## Physical evidence

The verifier walks D19's actual sketch geometry and radius ownership. It
then compares bytes generated from the independently recorded recipe in the
inherited enclosing map and persistence contexts.

| D19 resolved record | Span | Archive object | Persistent ID | Length owner | Live operand |
| --- | --- | --- | --- | --- | --- |
| G1 count and values | `[6786,7129)` | — | — | — | — |
| `D1`, 23.719 mm | `[6788,6985)` | 190 | 27 | 192 | arc slot 0, object 194 |
| `D2`, 11.137 mm | `[6985,7129)` | 197 | 28 | 198 | arc slot 1, object 200 |

The entire 343-byte G1 range matches D19 with SHA-256
`386c7c44ba4b5aaaab722c6729cbc7035a360f3e39e6b457b291cf1b6f64d01a`.
The generated geometry and value ranges also match jointly. The inherited
archive name class slot 4 and header allocation start 27 are explicit test
context supplied by the verifier. Neither is an emitter default.

The separately authored binary-exact model isolates inner and outer
changes to their respective binary64 fields. Translation of its centre
retains the complete G1 byte range. An independent class allocation and
parameter names change the native object map and value span while preserving
each owner, and an allocator reservation advances the IDs from 400 to 402.
The verifier refuses a crossed arc target, an alias to the seam's adjacency
object, a stale scalar and a driver from an unrelated but geometrically
identical sketch. The two fresh offline report processes returned the same
JSON and LF digest
`2fb7c34b412e3f6cf16741e47bbed4cb46d9adb8e6b2feea710095de8bf4275a`.

The pinned [curve correlation ledger](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CurveDiscoveryFieldCorrelation2026.json)
cross-checks 14 value rows from D19, D01CircleRadius, ControlCircle,
D20TwoCircles and D21EightCircles. It distinguishes kind 3 from 15 and covers
different arc counts, coordinates and radii. These are control and
discovery records, with no sealed P05 inputs read.

The strict research pipeline replayed the pinned D19 source independently.
At SDK `b48e4540` it retained 177 records, 1,561 fields, 64 unresolved items
and neutral SHA-256
`6b0adee661a63072185f6e6fd6e1edfe496dd52ded205447ebea2cc098c1e9e6`.

```powershell
python re/solidworks/WriterResearch/AnnularBoss/VerifyRadialValues.py --source $d19Archive --correlation $correlationLedger
```

Use the immutable D19 blob named in `DiscoveryCorpus.json` and the ledger
from the pinned #121 commit above, SHA-256
`488ae90f7ff88edcb38b673d83601a2e7411523b85f1506acd38984a6961a83c`.
See the [discovery replay command](SketchGeometry.md#physical-verification)
for the separate SDK process.

## Remaining owner measurements

The G1 span ends at 7129. The fixed-centre logical row is separate. Its G1
type 17 has its own `sgPointHandle` to centre slot 0. The ordered
`moDisplayRadialDim_c` children at `[7206,10319)` own the U1 registration,
text position, leader selection and style state. The [fixed-centre writer
and U1 handle writer](FixedCentre.md) now verify their respective records
within this range. D19 shows the two displays
but does not by itself distinguish all their constructor and after-edit
values. The radial text/leader path and its `ff80` selected leader,
`f6a0.f38` text point, and U1 value registration remain separate evidence.

For the discovery concentric Boss with outer radius 8.75 mm, inner radius
3.25 mm and depth 16.5 mm, retain a clean save pair and separate restored
contrasts for outer radius 10.375 mm, inner radius 4.875 mm and depth 21.625 mm.
For the position-only contrast, preserve both radii, move only the outer
display text point by `(+2.5, -1.25) mm` in sketch coordinates, and capture
the exact before/after selected leader and display registration. Retain the
centre-fixed relation and both active G1 targets in every capture. The
separately authored reversed-order input from the native plan should retain
the inner and outer targets by actual identity. It exercises an unproven
creation-order branch and remains reserved for evaluation.

No whole annular part was emitted or natively measured. The public writer
admission and the remaining logical, display, profile trim, chooser,
configuration and body requirements still apply.
