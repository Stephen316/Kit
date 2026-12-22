# Retained extrusion v2: frozen evaluation held

The frozen v2 candidate did not produce a prediction for any of the 213
regression files or the three hidden-window validation files. No numerical
match or mismatch, validation success, native acceptance, or production
readiness is established. All four wrong hypotheses were attempted for each
regression file and none was separated. The validation window has now been
opened and is no longer an unseen holdout for subsequent work.

The candidate passes source bytes, the native sketch identifier, and each
entity provenance span to `SketchExternalRef.identify_external_reference`.
It removes an extra profile entity only when exactly one span identifies a
point reference, and then delegates to the unchanged v1 predictor. Other
unsupported profile entities remain subject to v1 refusal. The implementation
record binds the v2 rule, v1, the reference identifier, the runner and their
project dependencies, with reader revision
`1a79a30326a9d241f4a913b9d3ac23ccf77114a8` in the aggregate rule hash.

Before evaluation, training P03 reproduced all eight original matches and
P04 all eleven, including every original comparison and wrong hypothesis.
Reversed direction, wrong support plane, and join versus cut separated on
8/8 and 11/11 respectively; ignored depth separated on 1/8 and 1/11.
The rule and runner were frozen in commit
`c453fefa31239edc325adabe70f930175d45870b` before regression. Their respective
SHA-256 hashes are `6c8df401822e2a41b51691678ad5b4d0efec0e1f6120b33db6229835defcf077`
and `318e3aeeda42019edfe51be03a10335510f7f2411a460f2469e210dfaf0ecf95`.
The v1 hash remains `4cc069e5eee118ca113f0cde7507e24e690513e257a84f7547f33ab245d063fd`.

The three disclosed campaigns were used to motivate this correction and are
therefore regression, not validation. Recovery held 111/111, feature ladders
held 33/33, and native placement held 69/69. Each held with
`'NoneType' object is not subscriptable` after the extra-reference filter.
Inspection of the existing strict neutral documents found that all 213 have
one active extrusion with `direction: null` and operation `join`; v1 expects a
direction vector and a first operation of `create`. The null direction is the
likely immediate failure, and operation is a further scope obstacle. Neither
is grounds to guess a direction or change the already frozen rule.

The single subsequent validation attempt strictly read three SOLIDWORKS parts
from `native-placement-2026-hidden-window`; all three held with the same
prediction error. This window has the same rectangular shape family and the
same authoring style, so it is not independent shape or author evidence.
Its source-bound `Measurements.json` records `application: solidworks`,
`status: completed`, native mass values and `authoring_only; neutral semantic
comparison pending`. Measurements were taken from that sidecar, not the neutral
reader. The source and measurement hashes, paths, measured values, reader
revision, frozen commit and hold reasons are recorded in the evaluation rows.
Regression negative rows group the four individually attempted, unseparated
hypotheses by source without changing their outcomes.

Commands used, in order, with the existing strict reads under `/tmp/full2/Output`
and `/tmp/ladder/Output` and the pinned checkout under `/tmp/reader753`:

```sh
PYTHONPATH=/tmp/reader753/src /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunRetainedExtrusionV2.py training
# P03 matched 8; P04 matched 11; separated counts 8/8/8/1 and 11/11/11/1
# commit c453fefa31239edc325adabe70f930175d45870b
PYTHONPATH=/tmp/reader753/src /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunRetainedExtrusionV2.py regression
# recovery held 111; feature ladders held 33; native placement held 69
PYTHONPATH=/tmp/reader753/src /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunRetainedExtrusionV2.py validation
# hidden validation held 3; process exited 1
```

The compact evaluation and knowledge records are under
`re/automation/Acceptance/RetainedExtrusionV2/`. The frozen rule was not
changed after evaluation. The correct resolution requires separate research
into source-bound direction and first-operation semantics and a fresh,
previously unseen validation cohort; this result is not a reason to reuse the
opened window as validation.

The v2 evidence hashes its implementation list together with the reader
revision, while the shared gate hashes the implementation list alone. The rule
chain therefore refuses this record instead of returning `held`. The record is
kept as published; a successor rule must use the gate's hash.
Its pins also name `GapRanking.py` and `WorkingFiles.py` as they were at the
freeze; both later changed for ranking only, so replaying this evidence needs
the frozen revisions of those files.
