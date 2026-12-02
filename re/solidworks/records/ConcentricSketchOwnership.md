# Saved annular sketch owner and reversed operand order

This measurement uses two independent native-authored concentric blind Boss
cases from collector revision `dd53f8a7c7dd5bf6174bb9b3ee9a5ce77b4b6ee3`,
SOLIDWORKS build `34.4.1.1011`. The [collector cases](../WriterResearch/AnnularLifecycleWitness/ConcentricCases.json)
and [custody protocol](../WriterResearch/AnnularLifecycleWitness/GeometryAndAdmission.md)
define the earlier authoring and reopen. The production reader uses typed
archive graph identity. The archived and native inputs remain in the native
owner's evidence store.

| Case | Native arc slots in creation order | Archive chain member and slot pairs | G1 native ID, selected arc slot and name |
| --- | --- | --- | --- |
| Discovery | `[0,1]` outer, `[1,2]` inner | `(2,1), (1,0)` | `27 â†’ 0 outer_radius_mm`, `28 â†’ 1 inner_radius_mm` |
| Held-out | `[0,1]` inner, `[1,2]` outer | `(1,0), (2,1)` | `27 â†’ 1 outer_radius_mm`, `28 â†’ 0 inner_radius_mm` |

The pinned #121 research automation `Classes.registry`,
`defs.ConfigPart.load_config` and `defs.ResolvedCore.load_resolved` consumed
both source streams with zero trailing bytes on all four baseline and
restored saves. Both cases retain arc member IDs 1 and 2, the shared centre
slot 0 and distinct same-endpoint seam slots. The two arc members carry
`f54=4`, `f38=1`, `fd0=1` and `fd8=1`. The present d5c0 chains select
their own member and slot pairs. Both display handles return to the same
sketch and their respective G1 value rows. The actual extrusion parent
object aliases the profile root and its typed end mode is forward blind.
Both native reopens retain radii 8.75 and 3.25 mm, depth 16.5 mm, two
selectable sketch regions, the analytic annular section area and a healthy
single body.

The discovery sketch binds its centre to an Origin proxy. The held-out
sketch fixes its translated centre at (4.125, -2.75) mm. Both relations are
independent of the annular-chain projection. [D19](AnnularSourceReadEvidence.md)
matches the ordinary outer-first control. Its source-owned chain and G1
checks passed using #121 `9e622542ab662366a47eb45f7b4761c2e5682694`.
The same real-archive projection checks refused D20 (separate centre slots),
D22 (the second member is a construction arc outside the active contour),
and ControlCircle (one member). These negatives prevent interpreting arc
count, matching radius values or geometry alone as proof of the profile.

The two unmodified public audit digests are
`69ac33d955cbb2e683bcbf1f86c0c5f24cbb0050a81f9715a871b5553b3770d6`
for `AnnularSdkClassification.json` and
`ebab18f395621289c7b070142be2ae9b78243732989b059d909cb3e0361e4fb6`
for `AnnularSdkAudit.json`. Before the projection, ordinary marker
normalization treated both circles as construction because the sampled
profile heuristic never reached their typed chains. The SDK and CLI
exposed empty references on the two radius rules. The production
`7df5d5f3` typed graph also stopped in CMgr at
`moLinkedAtomIdNode_c` schema 1. The #121 SDK graph passed CMgr and
stopped at the resolved `moSimpleSurfIdRep_c` schema 1, while the
pinned separate research reader reached the complete objects above.
An offline SDK component probe used the #121 typed link with the three
schema-one trim wrappers and the current projection. Both baselines and
both final restored saves exposed two closed loops and one correct
reference on each radius. The probe validated each resulting document.
The separate end-to-end command below checks the integrated public
dispatch with an unchanged runtime.

The #440 saved-reader provider follows the admitted linked-atom manager
schema, inherited Config-0 map, and saved resolved source variant through
the terminal data-object map. The cold reader still requires manager suffix
zero. Source graph verification resolved 288 map entries for discovery, 270
for held-out and 266 for D19. The pinned field trace matched every typed
node, value, object alias, binary64 value and span under the scoped overlay.
[Trim proof](AnnularLinkedTrimOwnershipEvidence.md) records the distinct
surface and segment identity classes and their historical file reference.
The native sketch has two selectable regions. The two projected loops do
not determine the selected region, whole-sketch consumption or output
partition. Those require separate feature-owner evidence.

The integrated candidate repeated the four pinned baseline and restored
reads in both SDK modes and a fresh CLI process, recovering the loop order
and both driving radius references in all twelve cases. Canonical verifier
JSON with a terminal LF is pinned by
`c7e4d48241aad31292e6f9cd9c47ccae2424bec85ccc1faa7c4e65047f971f4e`.
Run the D19 SDK and CLI regression at
`tests/Convert/Solidworks/SketchDimensionRecords/AnnularSketchOwnershipTests.py`
for the tracked source.


Run the verifier with `PYTHONPATH` set to the exact SDK checkout's `src`
directory and the original witness parent directory. Use
`--expect scope-missing` for the pinned baseline and
`--expect profile-and-radial` on a candidate with the typed saved
graph grammar. The verifier checks the original archive and receipt
hashes before any SDK or CLI read and requires both stages of each case.

```powershell
python -B re/solidworks/records/VerifyConcentricSketchOwnership.py --native-root $NativeEvidenceRoot --expect profile-and-radial
```

The source-pinned companion check exercises full SDK, design-only SDK
and fresh-process CLI. It does not interpret display text, write a
SOLIDWORKS part, exercise native edits on a Kit output or establish
complete reader acceptance.

The follow-up loaded both sketch and body ownership checks through all
four public paths on each of the same four archived saves.

```powershell
python -B re/solidworks/records/VerifyConcentricSketchOwnership.py --native-root $NativeEvidenceRoot --expect profile-and-radial --expect-centre --expect-boss --expect-body
```

The canonical follow-up report includes the separately asserted raw
Merge request, creation effect, and body name and visibility in each
of the sixteen records. SHA-256 with LF is
`8dc3e4577641fae776fd26026a64c0adbc9df29364059aaacd460a31e47cf2dd`.
The preceding `0e40fbef` report pinned the centre check in the JSON
path and the full sketch and Boss assertions in the other three paths.
Its digest `c3655a6960306248a62621269f0c9e57a65fb5e8ae7ea36c488f41346f84db88`
remains valid for that earlier verifier revision.
