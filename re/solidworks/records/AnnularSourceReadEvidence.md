# SOLIDWORKS annular source read boundaries

The fixed SDK reader recovers analytic annular geometry from the saved partition
in all seven P05 holdouts. It still leaves the revolve axis unresolved on 7/7.
The D19 discovery part also carries a valid analytic ring. Its portable sketch
still marks both contour circles as construction, leaves their radial values
rounded, and does not qualify those circles as the extrusion's authored region.
No new native session or public source-semantic promotion was used for this report.

## Discovery and controls

D19Annulus is an independently authored, privacy-normalized SOLIDWORKS 2026
discovery fixture. Its [source lineage](HistoryStreamSlice2026.md) and
[prior active geometry receipt](../measurements/2026/SolidworksCurrentFinOrientation01.json)
bind SHA-256 `2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439`.
It has an authored `CurveSketch` and an extrusion named `CurveBoss`.
Two cylinders and two planes share four closed rims with the correct side
and cap owners. The partition radii are 11.137 and 23.719 mm, the transverse
axis position is (5.371, −7.193) mm, and the cap stations are 0 and 11.731 mm.
Their analytic ring volume is 16,162.63387868 mm³ and the centroid is
(5.371, −7.193, 5.8655) mm. This derived result cross-checks the independent
geometry stream against observed source scalar values. The existing correlation
includes licensed radial-constraint edit readback. Its published evidence
does not supply a complete independent mass and centroid ladder.

| D19 resolved scalar | f64 LE offset | Exact value in metres | Current SDK value in mm |
| --- | ---: | ---: | ---: |
| `CurveSketch` `D1` | 6866 | 0.023719 | 23.72 |
| `CurveSketch` `D2` | 7025 | 0.011137 | 11.14 |
| `CurveBoss` `D1` | 12829 | 0.011731 | 11.73 |

The scalar scanner classifies these as `native`. The loader treats
`moLengthParameter_c.Value` as metres, but a value matching its circle radius
does not identify the driving handle or establish the enclosing archive return.
The older [serializer evidence](Serialize.md#5-molengthparameter_c--confirmed)
establishes the scalar encoding. The [entity-handle dispatch](Serialize.md#6-sgenthandle-and-its-20-subclasses-including-sgarchandle-sglinehandle--partial)
and [legacy sgCircleDim runs](VersionedRuns.md#65-mofaceref_c-sgextent_c-sgcircledim-modisplayradialdim_c-parallelplanedistancedim_c)
do not describe the complete modern linked radius and contour branches.

The strict ordinary circular-extrusion reader refuses D19 at the earlier
`moHistoryFolder_c` suffix. Its observed tuple is `(1, 0, 2)` and the
typed grammar expects `(1, 0, 0)`. The last word is the observed count of a
populated History-folder array. At byte 606 the next typed archive token is
`moHistoryFeatItemData_c`, where the narrow reader expects Selection Sets.
Changing only the expected count advances no item, so it leaves the same
owner boundary unresolved. [History count owner](Solidworks2026ArchiveCompatibility.md#count-owners-and-counterexamples)

The rest of the narrow circular path
requires one arc, a diameter, an Origin proxy, one outline handle and a single
cylinder. The five receipt-pinned P02 files are separate single-circle,
sketch-only controls. Their observed zero bodies and real non-construction
circle remain intact, including the alternate plane, units and diameter.

The broader typed archive parser in [#121](https://github.com/TryUniCAD/Kit/pull/121)
traverses both linked streams to their ends with zero missing or provisional
schemas. This recovers the source owners that the public projection misses.

| D19 linked owner | Archive object or member | Half-open span or selection |
| --- | --- | --- |
| History items | 120, 124 | `[606, 771)`, `[771, 890)` |
| Feature 26 sketch | 185 | `[6047, 10525)` |
| Outer radius | `sgCircleDim` 190, parameter 192 | `[6788, 6985)`, arc slot 0, display index 0 |
| Inner radius | `sgCircleDim` 197, parameter 198 | `[6985, 7129)`, arc slot 1, display index 1 |
| Fixed relation | type 17 | Point handle slot 0, the shared center |
| Inner chain | 215 | `[10533, 10620)`, member 2, arc slot 1 |
| Outer chain | 216 | `[10620, 10688)`, member 1, arc slot 0 |
| Blind extrusion 34 | profile feature 26 | 11.731 mm, retained profile is the actual root object |

Both arcs have the non-construction bit clear. Their separate seam slots 1
and 2 refer back to center slot 0. Both radial display handles alias the
same sketch object and select their own value row. The [pinned correlation](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CurveDiscoveryFieldCorrelation2026.json)
agrees on the archived D19 radius spans, values and geometry handle operands.
Its authored, fresh-reopen and edited observations also distinguish the
single-circle controls from D20's two circles with separate centers and
D21's eight circles with separate centers. Matching the number of circles
alone could misclassify D20.

## Reserved P05 evaluation

The seven native saves and benchmark reopens come from the original
[held-out receipt](../../automation/PairedCaptures/P05/solidworks-c3d4361662e0/receipt.json).
The receipt, measurement and individual archive hashes are checked before
evaluation. Historical controls verified a clean reopen and stable volume
and centroid. P05 never supplies a production rule or D19 source binding.

P05 revolves a four-line meridian in the XZ plane. Its authored construction
centerline lies along world Z, and each archived native reopen retains that
segment, its unary relation, and one fully defined region. Each reopen reports
axis selector type 10. The receipt gives the construction segment's identity
and the revolve selector's type separately. It does not record the selected
segment's persistent identity as returned by the revolve feature.
[Capture implementation](../../automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs)

The four named driver values agree with independent licensed readback across
all seven archive pairs, including restored base dimensions for the saves
that did not edit a given driver. Values alone do not prove which geometry
each driver controls. The current SDK emits the four contour lines plus
four sketch points and two opaque entities. It produces a native fallback
revolve definition and does not resolve the revolve axis kind or identity.
The source-owned relations and selection need their own typed grammar.

Analytic geometry checks that each rim belongs to the corresponding cylinder
and horizontal cap. All seven computed volumes and centroids match independent
licensed fresh reopens. Closed-ring specimens have four faces and four full
circular edges. The partial specimen has six faces, twelve edges, two radial
end planes and vertices on the +X and +Y rays. It sweeps through the positive
XY quadrant and independently gives 301.59289474 mm³ and centroid
(2.75868568, 2.75868568, 6) mm. The baseline ring gives 1206.37157898 mm³ and
centroid (0, 0, 6) mm. These checks cover saved geometry only.

## Reproduce

Run both passes from the exact code checkout using the normal research Python
environment. For a sparse checkout, `--inputs-from` may point to a complete
checkout containing the same pinned fixture bytes.

```powershell
python -B re/solidworks/records/VerifyAnnularSourceRead.py --partition discovery
python -B re/solidworks/records/VerifyAnnularSourceRead.py --partition holdout
python -B re/solidworks/records/VerifyAnnularArchiveOwners.py --reader <exact-PR-121-checkout>
```

The sampled source boundary is #440 at `81669d72aaf919e3950f9ab47a0a5bda9162117f`.
The separate measured principal reader/writer in [#121](https://github.com/TryUniCAD/Kit/pull/121),
including [#244](https://github.com/TryUniCAD/Kit/pull/244) and
[#248](https://github.com/TryUniCAD/Kit/pull/248), binds an actual selected
sketch line. At `9e622542ab662366a47eb45f7b4761c2e5682694`, the ordinary
principal profile reader explicitly refuses additional value drivers. Its broader
linked graph reader also stops on `sgPntPntHorDist` schema 1 on the original
P05 baseline. This verifies a current refusal on reserved bytes and does not
supply offsets or grammar for extending it.
[#247](https://github.com/TryUniCAD/Kit/pull/247) covers separate thin revolutions.

## Evidence needed for source promotion

For two-circle extrusion promotion, consume the existing linked decoder
after #121 integration and retain the actual contours, active body and
source diagnostics. Capture two independent baseline saves
and separate inner radius, outer radius, height, and center edits at the same
build. Read back the region's inner and outer outlines, ordered radial
dimension member identities, exact driving values, active body, volume and
centroid. Use D20 and one-circle extrusion negatives at the same public
SDK boundary. Retain the saved History-folder owners and use the recovered
native element identities when binding the individual sketch drivers.

For the revolve, use a discovery family independent of P05 with the same
constraint categories. Vary each driver in isolation and compare two native
valid axes with the same world direction but different persistent owners.
Record the revolve feature's selected entity and its persistent reference,
including the owner, ordered line points, mark and sense, before and after a
fresh reopen. Bind the actual `moLineRef_w` child chain and the sketch's G2
dimension handles before applying the frozen rule to P05. Neither equal
volume nor a collinear native sketch line determines selection ownership.
