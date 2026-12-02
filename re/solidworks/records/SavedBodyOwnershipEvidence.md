# Saved rectangular Boss body ownership

The six pinned SOLIDWORKS saves expose decodable active Parasolid geometry.
The existing public reader leaves that geometry unlinked from the design body.
The saved typed sketch, terminal extrusion and configuration atom do link in
the offline research read. The kernel omits the `BODY_MATCH` attribute
required by the existing warm body-name path. A stale partition with the same
atom and last modifying feature makes either integer alone insufficient.

## Exact source and narrow read boundaries

The private frozen `SavedReadAudit.json` has SHA-256
`c1ed46dabbcd3705c4a8f17e6bf8a8aa233dbcbaca5a4bc90367e538b56f4465`.
It pins the three edited and three restored archives, and the fresh licensed
reopen for each exact file. The captures used SOLIDWORKS 34.4.1.1011.
The verifier checks the audit, each archive, each native reopen receipt,
healthy reopen status, and unchanged observations after rebuild.

The compact public configuration reader stops at the sketch-block manager's
scene-concept state. It sees state 1, flags `0x40000000` and link `-1` at
Config-0 byte 22803. The ordinary path expects state 0. The scoped profile
already has a typed branch for state 1, including its `-1` link guard.
A diagnostic read with that existing branch completes the ordinary
configuration map to 111 on the first saved probe. This does not authorize
using that state across the ordinary public path.

The pinned [#121 reader](https://github.com/TryUniCAD/Kit/pull/121) completes
both the configuration and manager graphs for all six without provisional
or missing schemas. Its linked resolved graph enters the actual profile
object 176 at 5554, then refuses the trim surface class
`moSimpleSurfIdRep_c` schema 1 at token offset 11649, body offset 11674,
archive object 239. The class's compact format is already implemented in
the [typed contour reader](../../../src/convert/adapters/solidworks/Resolved/ContourSurf.py).
The generic linked reader does not register that allocation.

The instrumentation keeps the stopped, inherited class and object map and
continues with the existing compact parser. It reads the same profile
owner and contour in all six archives:

| Record | Typed evidence |
| --- | --- |
| Profile 57 | Resolved object 176, actual Front datum and self component |
| Trim surface | Object 239, `[11649, 12105)` |
| Contour edges | Native IDs 4, 3, 2 and 1, array ends at 12262 |
| Terminal Boss 71 | Object 258 starts at 12266, profile reference at 12337 |
| Transfer | Actual configuration atom object 58 and saved atom ID 101 |
| Local component | Actual inherited configuration root in slot 2 |
| Blind extent | Signed positive depth of 10 or 12 mm, full resolved return at 15307 |

Both reader paths and all corpus checks run offline. The diagnostic
continuation is confined to the evidence tool.

## Active kernel evidence

The physical active partition uses 173 typed records, including the actual
closed six-face body's 12 edges and 8 vertices. The configuration's
`moAtom_c` slot 58 occupies `[3036, 3136)`. Its native atom and producer
words agree with the attributes owned by the active kernel body.

| State | Atom words | Producer words | Archive match words |
| --- | ---: | ---: | ---: |
| Three edited saves | 101 | 71, 71 | 1551, 1551 |
| Three restored saves | 101 | 71, 71 | 2101, 2101 |

The owning attribute list has `ATOM_ID_2001` and
`LAST_BODY_MODIFYING_FEATURE_ID`. It has no `BODY_MATCH`. The two archive
match words alone cannot establish their absent kernel counterpart. The
exact #121 named-body path requires that kernel counterpart alongside the
resolved output atom and physical topology.

The [loader-backed partition mark layout](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/OrdinaryPartPartitionLoad2026.md#kernel-marks-are-not-persistent-node-ids)
identifies the feature mark and configuration activation records. The
saved Boss mark is 8 on all edited saves and 10 on all restored saves.
The Config-0 activation mark is 2. All six agree with the actual rollback
kernel mark pairs (8, 2) or (10, 2). The values identify marks within each
saved model's own partition.

Each persisted active partition agrees with the typed profile extrusion on
all eight vertex positions and twelve unordered edge endpoint pairs. Its
computed volume and centroid also agree with the independently retained
licensed fresh reopens. Edited dimensions are 41 mm width, 23 mm height, and
12 mm depth in three separate samples. Restored volume is 8000 mm³.

## Controls and limit

The verifier reads all eleven P04 captures through the public SDK. They
retain their original linked terminal Cut and measured body volume. It
then makes three in-memory research variants by replacing only the selected
partition stream in the exact saved 41 mm host. A foreign P04 Cut partition
and a stale 40 mm restored sibling both remain readable as raw geometry.
Both disagree with the typed host profile on the vertex and edge sets.
Neither receives a public design-body attachment. The stale sibling
preserves the host's numeric atom and last-modifier IDs while reporting
8000 mm³ against the original host's 8200 mm³. A different edited sibling
has the same Boss and activation marks, atom/last-feature IDs and archive
match words as the host but volume 9200 mm³. Its transferred partition
also fails both typed shape comparisons and stays unlinked.

The verifier then temporarily routes only its nine experiment inputs
through the existing alternate sketch-block grammar in the same SDK
process. That configuration-only change returns the correct geometry
summaries on all six original saves. It also wrongly links the foreign
Cut as the host's Boss with eleven faces and 7680 mm³, the stale sibling
with six faces and 8000 mm³, and the same-mark edited sibling with six
faces and 9200 mm³. All three differ from the typed host geometry.
These are counterexamples to admitting
the configuration state by itself. The process restores the original
reader at the end of the experiment.

The existing production guard remains in effect. Any warm-body rule needs
the terminal feature's physical atom link and a validated active shell,
with a documented distinction between a supported native identity binding
and a derived source-geometry comparison. The read experiment supplies
neither a kernel `BODY_MATCH` field nor native output qualification.

## Reproduce

Use the normal research Python environment and an exact trusted #121
checkout at `9e622542ab662366a47eb45f7b4761c2e5682694`.
The private audit must have the original reachable local archives and
reopen receipts. The tool emits hashes and analysis without local path
names. A sparse worktree can supply a complete fixture checkout with
`--fixtures`.

```powershell
python -B re/solidworks/records/VerifySavedBodyOwnership.py --audit <frozen-audit> --reader <exact-PR-121-checkout>
```
