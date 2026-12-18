# Hole support qualification controls

`HoleSupportChallenge.Prepare(exposed, claimed, source_revision, baseline,
snapshot, build)` prepares two training and two validation `hole-support-qualification` cases with
seed heights of 8, 12, 16 and 20 mm. It compiles each case through the existing
catalogue validator, checks exact recompilation and rejects overlap among all
case, edit and variant tokens and the supplied exposure and claim sets. The
returned qualification plan and digest are pinned to the supplied source,
baseline, guard snapshot and native build. Preparation starts no native process and grants no
capture authorization.

The separate `hole-support-qualification` recipe requires the `seed_height_mm`
option from 6 through 50 mm and reuses the bounded simple-hole authoring path. The seed height, selected top-face point, generated hole
center and independent expected mass properties follow this option. Existing `hole-simple` cases retain their original recipe hash and compiled program. The existing automatic
progress capture discriminator is unchanged and does not admit this recipe;
these controls require a separate qualification owner and its normal guards.

Offline verification used the actual exposure database to prepare four
role-disjoint cases, checked case recompilation, variants, edits and expected
bounds, rejected invalid heights, and compared the default compiled case with
its pre-change bytes. The full catalogue sources compiled against the installed
interop assembly. No native capture or acceptance was performed.
