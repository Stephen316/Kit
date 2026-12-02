# Ordinary annular Boss sketch geometry

`write_annular_geometry` generates the version-19000 ordinary `sgSketch`
geometry arrays for two distinct nested full circles with one fixed shared
centre. The caller supplies centre coordinates and ordered outer and inner
radii in metres and the enclosing archive allocator. The output begins at the
point count and ends immediately before the first value-dimension count. It
does not write a part or a complete sketch.

The constructor uses the format rules in [PR #121's curved-sketch construction
record](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CurvedSketchConstruction2026.md),
[curve field correlation](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CurveDiscoveryFieldCorrelation2026.md),
and [adjacency registrar evidence](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CircleAdjacencyRegistration2026.md).
The measured disjoint-circle set has separately owned centres and no driven
geometry. The measured one-circle Boss has one radial dimension. The annular
local-body import builds B-rep geometry without editable source history. The
reserved P05 annular revolution controls exercise a different feature and
did not supply discovery or validation data for this emitter.

| Field | Rule for this block |
| --- | --- |
| Centre point | The input position, with the fixed-centre entity display and retained logical incidence for the bounded source branch |
| Two seam points | `(centre.x + radius, centre.y)` with ordinary positive circle orientation and no independent solver constraint at either seam |
| Point order and IDs | Centre, outer seam, inner seam in the point array. First-use order for each arc's start, end, and centre gives creation IDs 1, 2, 3 on outer seam, centre, inner seam |
| Point role tallies | Both seams have two endpoint uses. The shared centre has two centre uses; coordinate equality alone never creates an alias |
| Arc IDs, endpoints and centre | Permanent and creation IDs follow arc order. One actual endpoint is written twice per arc and both arcs target the same actual centre slot |
| Local adjacency | Each seam allocates one distinct `sgArcHandle` for its arc slot. The second adjacency slot is null. The shared centre has no adjacency handles |
| Group counts and other members | The geometry primitive types absent in this bounded ordinary profile have empty counts |

The same archive/member primitives write the common entity fields, local
point pose and compact class definitions used by other research writers.
The loader evidence establishes the role and allocation rules. The solved
display state and widths in the emitted branch match the D19 field
correlation. New native measurements must establish the same profile when
these fields accompany a complete annular sketch and feature.

## Physical verification

The disclosed D19 discovery input is SOLIDWORKS-authored. Its independently
recorded Front-plane recipe specifies centre `(5.371, -7.193) mm`, outer
radius `23.719 mm`, inner radius `11.137 mm`, and blind depth `11.731 mm`.
Depth is outside this geometry block. In the 14,000-byte resolved stream,
the sketch record starts at 6047, its point count at 6049, its point rows
at 6053, 6195 and 6362, and its embedded arcs at 6530 and 6642.
The two adjacency objects are 187 and 188 after defining their class at 186.
The four-byte group counts after the second arc end at 6786.

Generating from the separately recorded recipe produced the exact 737 bytes
at `[6049, 6786)`, SHA-256
`717a839affbd71f9b5b99d8581d4641b1d746927dce1d1747e1488fbe73c3d0b`.
Independent changed-inner-radius, changed-outer-radius, and translated-centre
models each changed only the coordinate fields of their affected points.
An independent model with an existing class allocation produced 722 bytes
and re-read two distinct handle instances. An altered inner arc that
references the outer seam was refused. Two fresh verifier processes returned
identical evidence, SHA-256
`8e13946cd8b034899c2ad286e0b339ffb01b33f091426b289e4c9251f8a10b99`
for the emitted JSON record followed by LF.

The deterministic research reader on SDK `81669d72` separately decoded the
source from its pinned Git blob. Its neutral digest was
`6b0adee661a63072185f6e6fd6e1edfe496dd52ded205447ebea2cc098c1e9e6`.
The receipt reports 177 records, 1,561 fields, and 64 unresolved items,
with portable completeness and native acceptance still open.

```powershell
python re/automation/SolidworksReader.py --manifest re/solidworks/WriterResearch/AnnularBoss/DiscoveryCorpus.json --asset re/solidworks/v2026/corpus/curves-discovery/D19Annulus.SLDPRT --output $newReaderOutput
python re/solidworks/WriterResearch/AnnularBoss/VerifySketchGeometry.py --source $d19Archive
```

`$d19Archive` is the unchanged D19 file from the manifest. The model
constructor itself neither reads that file nor depends on the fixture.

## Next physical and native evidence

At 6786 the same sketch owns a two-element G1 value-dimension collection.
D19's `sgCircleDim` rows begin at 6788 and 6985 and end at 7129.
They own independent length parameters `D1` and `D2`, and each owns an arc
handle distinct from the adjacency handle. The
[G1 value writer](RadialValues.md) now constructs that complete range with
the same allocator and actual local arc objects. A fixed-centre `log_g1` row at
index 0 holds a separate point handle targeting slot 0. The `suObList` at
7206 owns two `moDisplayRadialDim_c` instances and ends at 10319.
The display bindings and their annotation ordering and composed
allocator state still need a two-circle generative proof. The linked region
and trim loops, direction and depth owner, feature chooser, populated
configuration atoms and body-cache composition are outside this geometry
block. The existing public writer admission still applies.

Request a distinct Front-plane two-circle Boss capture from the native owner.
Author a new off-origin shared centre with nested radial drivers and an
independently authored blind-depth driver. Measure healthy stock controls
before and after the batch. Save twice, then vary outer radius, inner radius,
and depth individually. Restore each dimension, save after final restoration,
and reopen the exact restored file in a fresh process. Retain the native
centre identity, all four local point/arc use relationships, the two distinct
radial parameter and display bindings, both ring owners and senses, the
sketch/support/depth relationships, body count, volume, area and centroid.
Use a second independently authored nested-circle recipe for held-out
generation and measurement after these rules are frozen.
