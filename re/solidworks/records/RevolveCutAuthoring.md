# Revolve-cut baseline authoring

Task: `family:revolve:cut-revolve` repair. Date: 2026-12-10.
Application: SOLIDWORKS 34.4.1.1011. Supersedes the mark-4 axis change proposed in PR #570.

## Case

Seed: cylinder radius 10 mm, z = 0..10 mm, extruded from the Front Plane.
Cut: radial rectangle r = 8..10 mm, z = 0..h on the Top Plane, revolved 360 degrees about world Z.
The cut's outer face (r = 10) and bottom face (z = 0) lie on the seed's faces.
The removed volume is 36·π·h mm³.

## Confirmed

- `revolve-cut` is the only revolve recipe with a seed body and the only one with `IsCut = true`.
  The midplane, two-direction and thin recipes make new bodies with no seed.
- The `XZ` basis maps recipe (u, v, n) to world (u, −n, v), so the profile lies at z = 0..h, inside the seed.
- The seed path extrudes in +Z: an `extrude-up-to` case from the same seed path measured bounds z = 0..30 mm, with the block seed at z = 0..10 mm.
- Run09 (source pin `3d6f8f40a`): 22 failed first phases, all with `Create typed revolution`, which only `RevolveProgram` raises.
- Run09 and Run10 without the axis selection: midplane, two-direction and thin wrote a receipt in 86 of 87 case directories.
- PR #570 canary (axis selected at mark 4): all 8 cut cases failed with `Create typed revolution`.
  The midplane and two-direction cases failed with `Recipe binding must own a driving dimension`. The thin case failed its body measurements.
- The installed API help for `FeatureRevolve2` requires the profile at mark 0 and permits the axis at mark 4 or 16.
  It gives no error output. Its examples make cuts only with `FeatureRevolveCut`, not with `FeatureRevolve2`.
- `FeatureCut4` with `UseFeatScope = true` and `UseAutoSelect = true` created cuts in earlier scope work, so those flags do not by themselves stop a cut.

## Refuted

- Missing axis selection as the cause: selecting the axis at mark 4 did not change the cut result.
- The mark-4 change as neutral: with it, all three boss recipes failed, and earlier runs without it did not. The canary controls recheck this.
- Seed below z = 0 (a face-only contact): the seed position is measured.

## Partial (open hypotheses)

| Hypothesis | Support | Confirmation |
| --- | --- | --- |
| Coincident outer cylinder (r = 10) stops the boolean | All failing cases use outer radius 10. `swBodyOperationPartialCoincidence` exists in the API. | Probe `temporary_cut.error_code = 1040` on outer 10, and the outer 9.5 and 9.0 cases accepted |
| Coincident bottom plane (z = 0) stops the boolean | All cases share z = 0 | Outer below 10 still fails, with code 1040 in the probe |
| Cut flags in `FeatureRevolve2` (`IsCut` with `Merge = false`) | The cut is the only call with `IsCut = true`. No vendor example of a `FeatureRevolve2` cut | Probe `boss_created = true` and `temporary_cut.error_code = 0` with positive volume, while the feature is null |
| Sketch inference adds relations to seed edges | An earlier circle case changed size next to the seed. The cut corners lie on seed edges | Probe relations with external entity types or a driven dimension |

## Canary

Ten cases at most, one batch: revolve-cut at the default and h = 2.7535 (outer 10), outer 9.5 at h = 2 and 2.7535, inner 7 with outer 9 at h = 3, outer 9.9999, h = 9.9999, and the midplane, two-direction and thin recipes as controls.
Read `revolution_probe` in each failed case's `first-timings.json`.
