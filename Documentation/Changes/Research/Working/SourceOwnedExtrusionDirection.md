# Source-owned extrusion direction experiment

Continued in [Direction of a boss on a principal plane](PrincipalPlaneBossDirection.md),
which measures the direction without a sketch plane.

This research-only read entry delegates to the existing typed owner and holds
unless exactly one native boss exists and its local blind direction is identified.
It retains the end record, direction word, and the referenced typed classes as
provenance. It does not change the reader or establish writing or product support.

The split was selected before evaluating any direction beyond the seven files
listed in [the prior investigation](ExtrusionDirectionGap.md):

- Training: all 111 retained `feature-ladder-recovery` regression sources.
- Validation: all 33 `feature-ladders-2026` regression sources except every
  previously inspected source (two files); 31 sources remain.
- Regression: all 69 retained `native-placement-2026` regression sources.

The three campaign manifests represent separate sets of saves, but the recovery
campaign completes missing batches from the feature-ladder programme. Its
`solidworks-060-original.py` is byte-identical to the corresponding original
feature-ladder recipe. Separate authoring lineages for training and validation
are therefore not established, despite their distinct campaign labels. The
pre-registered split does not satisfy the requested independent-lineage claim;
it must not be replaced after seeing validation. Source identities and exclusions are frozen in
`DirectionSplit.json`. Negative hypotheses and held measurements must remain in
the reports, and a contradiction must not lead to validation refitting. The
retained native measurements, not the neutral reader or the candidate, must
decide the direction. No SOLIDWORKS process is run for this experiment.

## Retained evidence limit

The captured ground-truth files bind centroid, mass, and source hashes, but
do not record the measured sketch-plane origin or normal. A centroid alone
does not locate a body relative to that plane. Using the candidate's decoded
plane would make the supposed measurement depend on the rule being tested.
Consequently every comparison is retained as held, including both wrong-reverse
and wrong-axis negative hypotheses. Training has 111 held rows, validation 31,
regression 69, and negatives 222; none matched or contradicted. The chain's
verdict is `held`, with evidence level `none` and lookup `refused`. The typed
candidate itself identified 15 training, 31 validation and 24 regression
sources; it held the other 96 training and 45 regression sources. No validation
or gap closure is claimed. The earlier `disclosed_disjoint` input label is a
requested level, not evidence that the shared recipe lineage was independent.

The offline queue accepts a `stage:missing_extrusion_direction` rule worker
in addition to recipe-keyed workers. It creates a separate rule job only for
an eligible decision with usable sources; it does not admit capture or change
the original decision. The direction worker evaluates the frozen record and
waits on its held evidence rather than applying an unvalidated result. Existing
midplane recipe selection is unchanged.

To resolve the measurement limit, retain source-hash-bound native observations
of the sketch plane's world origin and normal as well as centroid or bounds,
with healthy bracketing controls. The current experiment does not prove native
acceptance, production support, a general direction grammar, or a write rule.
