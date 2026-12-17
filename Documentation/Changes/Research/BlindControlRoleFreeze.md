# Freeze blind control roles

`BlindControlFreeze.FreezePair` prepares two training and two validation P03
controls together before capture. It stores the source plan and case pins,
revision, native build, exposure and claim fingerprints, each case pin and its
replayed planner digest. The validation role is selected against the training
cases and all their planned edits and variants. The manifest does not authorize
capture.

An identical restart reproduces the same manifest; changed inputs or conflicting
manifest content are rejected. This strict freeze operation is for preparation:
a later workflow must verify and consume the original manifest as exposure changes.
An offline smoke used the retained exposure store and real planner, confirmed
role disjointness and an identical restart, and rejected a changed native build.
No capture was started.
