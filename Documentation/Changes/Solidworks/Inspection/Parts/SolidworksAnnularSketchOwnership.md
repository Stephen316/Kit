# SOLIDWORKS annular sketch ownership

The SOLIDWORKS part reader can project two full circular chains and two
independently driving radial relations from an ordinary concentric blind Boss.
It requires the resolved Boss to own the actual sketch profile. Both archived
chain member IDs must name their corresponding live arc slots. Each radial
display must return to the same sketch and the value row whose arc handle
selects its driver. The reader keeps the saved chain order and retains the
existing sketch, circle, parameter and relation IDs. The two closed chains
are sketch loops. The operation's region selection and the body's
partition owner still require independent evidence.
The radius parameter comes from its live binary64 length owner. D19's visual
labels round both values to two decimals, while its editable values retain
23.719 and 11.137 mm.

Use the ordinary public SDK part reader or `kit decode`. Design-only and full
reads use the same sketch projection. A source that cannot prove these links
retains the existing projection. Body and partition handling, centre constraints,
annotation presentation and explicit shaded-region selection follow their
existing paths. The change grants no SOLIDWORKS writer admission.

The recorded D19 geometry, chain and driver proof distinguishes this source path
from the one-circle control, D20's disjoint circles and D22's construction arc.
The exact #440 SDK baseline `7df5d5f357d373bf7dd1336870663f1455128aa8` was
replayed through full SDK, design-only SDK and fresh-process CLI across two
native-authored baselines and their final restored saves. All twelve results
retained radius and depth values with no projected chain or radius reference.
The research verifier pins those archives to the independent fresh-reopen
receipts. All twelve linked-reader SDK and CLI checks recovered both
loops and one correct reference per radius. D19 passed the shared-queue
SDK and CLI process test with the same production reader. See the [native owner comparison][owner-proof] for the reversed
held-out circle creation and the verification commands. This establishes
the feature subset. Source preservation and application acceptance require
their own evidence.

[owner-proof]: ../../../../../re/solidworks/records/ConcentricSketchOwnership.md
