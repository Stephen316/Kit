# Perpendicular mate supervisor preparation

`AssemblyMatePreparation.Prepare(root, revision, directory, family="perpendicular")` creates separately pinned prepare-only training and validation plans for the perpendicular-face fixture. Training uses 50 and 60 mm offsets; validation uses 70 and 80 mm. `VerifyPrepared` binds both role requests and plans to the fixture family and pinned source, and `StagePrepared` stages a selected role with an unavailable native resource, zero initial attempts and the existing precharged owner fence. The default remains the parallel family. No automatic native authorization is granted.

Offline checks used the actual catalogue and host profile to prepare and stage both perpendicular roles, verified distinct role pins and disjoint offsets, and rejected changed requests and family swaps. No vendor application was started; native mate behavior remains unverified.
