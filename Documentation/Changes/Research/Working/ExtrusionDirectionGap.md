# Retained extrusion direction: typed-owner investigation

This is research, not v3, validation, production decoding, or native acceptance.
The base is `1d2eb021219a4375366bb32a927a8e19fcbba62a`; the read-only reader
is `1a79a30326a9d241f4a913b9d3ac23ccf77114a8`. The prior v2 evaluation consumed
all 213 regression files and the three hidden-window files. None is blind
validation; the hidden files were not reopened here.

## Where the null originates

In the pinned reader, `Core/Adapter.py:BuildExtrude` constructs the neutral
`ExtrusionFeature` without setting `direction`. `BuildFeature` then calls
`Core/BossProjection.py:BindBossAxis`. That function returns the original
null unless the join has an `extrusion-end-spec` archive span, a bound
rectangle, and the same boss owner in that rectangle. It does not emit a
hold when any condition fails. `TimelineOp` initially maps native `join` to
neutral `join`. `Timeline` changes the first join to `create` only when the
profile has typed lines or `creates_base_body` and the dependency checks pass.

The individually traced regression controls and edits from all three campaigns
are container format 4, generation 19000, Config-0; their boss is
`moExtrusion_c` schema 1, operation family/code/schema 320/0/64, and its
`moEndSpec_c` is schema 1. `ReadRectPart` reaches `ContourTrim.py:ReadRectTrim`
and raises `ArchiveError: one cached trim surface: got (0,), expected (1,)`.
`Core/OrdinaryRead.py:ReadRectSupport` catches that and returns the old model
without a diagnostic. Hence neither the rectangle nor `AttachRectBoss`'s end
span and base-body proof is attached, and `BindBossAxis` silently leaves null.
Independently, `WithTypedNative` calls `BindPrismIntent`; for the traced
regression files the latter raises `the typed profile has no ordinary closed
line loop` and the former silently returns the old model. This also leaves
`TypedLines` unavailable to the first-operation test. This explains the
traced paths, not a claim that every unexamined file takes the identical path.

P03's baseline is the same generation and boss/end class schemas, but has a
cached trim accepted by `ReadRectPart`: `AttachRectPlane` and `AttachRectBoss`
attach the rectangle, end span and terminal-base proof, so `BindBossAxis`
sets the direction and `Timeline` emits `create`. P04's ordinary rectangle
path instead holds on its configuration; its two-operation path is
`Core/Cut/CutEqProjection.py:ReadCutArchive`. `ReadCutLinks` builds the
rectangle and boss, `AttachRectPlane`/`AttachRectBoss` bind them, and
`CutBaseBoss` proves the earlier boss output is the cut's target before
marking it as base. The cut's separate `Core/Cut/FaceProjection.py:BindCutAxis`
uses the proved cap frame. P04's full typed graph currently holds at
`moRelation_c` schema 1; the present research candidate therefore holds P04,
notwithstanding the reader's narrower successful cut path. P03's typed prism
path also holds at its line loop: its successful rectangle route is separate.

## Typed evidence and limits

`re/automation/InferenceGrid/Authoring/Independent/ExtrusionDirectionOwner.py`
exposes `identify_direction(raw, feature_id)` for a positive **native integer**
feature ID. It returns `identified` with axis, reverse flag, effective world
direction, source hash, owner/class/reference spans and datum evidence, or
`held` with a reason. It accepts only a single blind local boss with the
source-bound typed extrusion -> sole profile -> local principal front datum
chain, matching profile transform, no explicit direction reference and the
owned end's `f8c` reverse word. It reuses the typed archive graph and class
map, `ReadExtrude`, `ReadPrismFrame` and `BossDirectionState.ReadDirections`;
it does not substitute the neutral sketch normal or infer a sign from mass.
Unsupported classes, alternate frames, directions and end modes hold. It is a
candidate, not a replacement for the reader or a prediction rule.

For each of the seven checked disclosed files, the typed local datum yields
`[0, 0, 1]`; the end word independently supplies forward or reverse. The
check reads the native source/measurement hashes from the pinned campaign
manifest and the ground truth, verifies bracketing controls and the finished
reader receipt, then checks the measured centroid lies on the decoded side of
the typed origin. Recovery `solidworks-060` control and depth-4 edit and
`solidworks-061` depth-19 edit have reverse set and measured z centroids -5,
-2, and -9.5 mm respectively. Feature-ladders `solidworks-048` control and
width edit, and native-placement `solidworks-000` control and width edit,
have reverse clear and z centroid +5 mm. These are sign comparisons, not full
volume, profile or native acceptance comparisons. Flipping the typed reverse
word flips each result and makes it oppose the measured centroid; the wrong
owner and a corrupted support class reference both hold on all seven. The
mutations are in-memory damaged controls, not saved or reopened CAD parts.

The same seven have exactly one decoded native operation. `ReadSavedAtom`
follows its typed output to the unique configured atom, whose producer and
modifier both identify this boss; this supports a base-creation interpretation
in this bounded single-operation cohort. P03/P04's independently measured
baseline first boss is `create`, and P04's subsequent feature is a cut. A
native `join` code or Merge Result flag alone does **not** prove creation in
general; no general first-operation classifier is supplied. Native body and
history semantics still require independent qualification.

## Gap ranking

A null-specific missing-direction gap was hidden before this change. `ReaderEvidence.py` does
emit the generic `direction_frame_operation_require_independent_evidence` for
**every** extrusion regardless of whether its direction is null; `GapRanking.py`
forwards it as `unverified_semantics` with the owner and definition path. For
the inspected recovery receipt, `directions` is a provisional authored flag,
not a held missing-vector report. `GapRanking.held()` only takes explicit
`status: held`, so that receipt does not expose the null either. Thus there is
a generic uncertainty gap, but there was no distinct missing-value gap.

`GapRanking.issues` now yields `missing_extrusion_direction` for every active
`ExtrusionFeature` whose direction is null, with the exact step owner and
`/feature_timeline/$tuple/<index>/definition/direction` path. The generic
independent-evidence gap and all focused reader holds remain, and neither a
provisional reverse flag nor an identified candidate removes the new gap.
Over the two retained runs, 408 of 445 and 248 of 251 active extrusions have no
direction.

## Reproduce and next blind capture

Use a Python 3.14 interpreter and the pinned, unmodified reader. From the
repository root:

```sh
export PYTHONPATH="/tmp/reader753/src:$PWD/re/automation:$PWD/re/automation/InferenceGrid/Authoring:$PWD/re/automation/InferenceGrid/Authoring/Independent"
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckExtrusionDirectionOwner.py --evaluation re/automation/Acceptance/RetainedExtrusionV2/feature-ladder-recovery-regression.json --indices 0 2 5 --reads /tmp/ladder/Output
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckExtrusionDirectionOwner.py --evaluation re/automation/Acceptance/RetainedExtrusionV2/feature-ladders-2026-regression.json --indices 0 2 --reads /tmp/ladder/Output
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckExtrusionDirectionOwner.py --evaluation re/automation/Acceptance/RetainedExtrusionV2/native-placement-2026-regression.json --indices 0 2 --reads /tmp/ladder/Output
```

All seven returned identified, positive centroid projections, a flipped
opposing result and held wrong-owner/corrupted-class controls. The scripts
accept regression evaluations only; they do not open the hidden-window files.

For the smallest new blind check of a **future frozen** v3, obtain one fresh,
independent authoring lineage with a previously unseen single-blind boss on a
supported front datum: a healthy forward control, a reversed **and depth
edited** challenge, and the same healthy control reopened afterwards. Commit
and hash the implementation and disjoint source roster before unsealing the
challenge and native measurements. Record native feature type and order, sketch
world frame, reverse flag, depth, body count, volume and centroid, with source
and measurement hashes and healthy before/after controls. Compare both the
candidate and the wrong-reverse hypothesis without refitting. This single
three-save bracket is a minimal direction/base check, not broad shape,
non-front-frame, authoring, operation or native-acceptance qualification; any
held candidate requires a new blind capture after repair.
