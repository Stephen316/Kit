# Saved annular sketch centre relationships

The centre of each concentric pair is the same local `sgPoint` array
member. Both typed arc centre selectors name that member. Its source point
has two centre uses and one constraint reference. The terminal Boss's
parent handle aliases this profile root. [Annular profile and radius evidence](ConcentricSketchOwnership.md)

| Source | Independent observation | Saved constraint owner |
| --- | --- | --- |
| Native discovery, baseline and final restored | Coincident, native type 9, point IDs `[3,4]` and `[0,2]` at the Origin | G2 `f80=9`. Its first local handle reaches the distinct subtype-one proxy at slot 3. Its second local handle reaches the actual centre at slot 0. |
| Native held-out, baseline and final restored | Fixed, native type 17, point ID `[0,2]` at (4.125, -2.75) mm | G1 `f80=17`. The one local point handle reaches the actual translated centre. There is no external member or G2 row. |
| D19 pinned discovery corpus | Saved fixed centre at (5.371, -7.193) mm | The same one-operand G1 rule, separately recovered on #121. |

Both branches use an unsuppressed logical record with no driving parameter.
The [fixed-point loader and solver evidence](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CircleCenterFixation2026.md)
binds logical type 17 to the native point fixation operation. The native
reopen supplies the independent type 9 and its operand order for the
discovery model. The [existing narrow circular reader](../../../src/convert/adapters/solidworks/Sketch/CircularMembers.py)
also verifies a G2 Origin join with a separate proxy.

On the discovery source, the proxy's `ext` reaches
`sgExtEnt_c.f08 → moSketchExtRef_w.f58 → moCompSketchEntHandle_c`.
The component's `f58` is a local `moUnitComponent_c` whose owner aliases the
current Config-0 part object. Its `f20` resolves the unique type-20 ghost
row in that same part's `fd90` list. Its feature selector `ff0.f00`
resolves the actual `moOriginProfileFeature_c` root and its typed
`f0f8` handle selects a point in that actual Origin sketch. The selected
point is the datum, with `fe4=1`. Its saved coordinates agree with both
the proxy and local centre. Coordinate agreement alone cannot establish
which part, feature or sketch point the component refers to.
[Origin proxy loader and ghost evidence](../WriterResearch/OriginProxy.md)

The verifier applies four single-reference negative controls to the decoded
discovery graph while keeping every saved coordinate the same. It refuses
an equal-valued part object that lacks archive identity, a non-Origin
feature, an unrelated ghost ID and an out-of-range point slot. These are
typed graph mutations in memory. The original archive and receipt hashes
stay pinned. The discovery component starts at ResolvedFeatures offset
6325 and its owned datum feature starts at 4619 in both checked saves.
The held-out G1 handle starts at 6960. The independent D19 G1 handle
starts at 7180.

```powershell
$env:PYTHONPATH = Join-Path $PinnedPr121Checkout src
python -B re/solidworks/records/VerifyAnnularCentreOwnership.py --reader $PinnedPr121Checkout --native-root $NativeEvidenceRoot
```

The verifier uses the complete #121 research automation. It validates source
and native receipt custody before comparing the saved relation and actual
operand IDs. Two fresh offline processes returned identical reports.
The SHA-256 of their canonical result plus LF is
`d9f96420cb1ce4accbab8e4749e5950c18555eb9aca19909427e9ae444af45d3`.
Public neutral binding of the shared centre and its distinct
external peer is a separate production change. This evidence covers saved
relationship ownership, with no transfer of writer or native output
acceptance.
