# Fractional recipe circle authoring

Task: `A08c-CircleDriving`. Owner: circle repair implementation agent.
Branch: `fix/recipe-circle-driving-20261210`. Date: 2026-12-10.
Delivery: [PR #565](https://github.com/TryUniCAD/Kit/pull/565).
Source failure pin: `9c6c94170f85c32bc5d7bcc4adb4733dac39a6a3`.
Run: external `Run04`; original job `catalogue-capture-batch:961d09847d22b0baaba910823bf0c9cd51da32a778f1920a30c129430f83fecd`.

## Confirmed

- Configured cases `ac47027c3b93b36d` and `413fa3bfac5f9381` carry diameters 19.672 and 19.261 mm respectively.
- Their baseline, edit and variant programs retain those values. `Millimetres` multiplies by `.001`; circle radius receives half that result.
- `BuildProgram` uses the requested basis and millimetre document settings for construction; `BuildCase` applies inch display units only afterwards.
- Repeated worker logs show baseline-b, both independent edits and units-inch saved, followed by diameter readback 0.02 m.
- Variant ordering identifies basis-yz as the failing variant; the original logs do not explicitly name it.
- `SetName` renames and verifies `SystemValue`; it never sets it. The circle path has no `AddToDB` guard in the failure pin.
- Original checkpoints were verified against the hashes in the supplied diagnosis. Five accepted circle cases use the identical typed path, face support, origin `[20,10,10]` mm and variant list: diameters 17.069, 19.124, 16.658, 16.521 and 15.425 mm.
- The 13.37 mm case completed authoring but has a separate edit-semantic rejection. It is not counted as accepted.

The 19.124 mm control is in checkpoint `315b87be350ce3205eca437cceb17d99073b4d3ed2f0e600ed72560a696798fe.json`, SHA-256 `fc34f819adbb29242c1c9c2d0839f41d3f98e08a8d691e89a30100b438615e70`.
Its configured-case SHA-256 is `d17dd67c5a1f0582568e4059494315782fb20de8d8ea9b5f4ea5e1d3feba447c`.
Its measured diameter binding is 19.124 mm in units-inch, basis-yz and basis-xz.

## Partial: native mutation mechanism

The vendor documents that `AddToDB` bypasses inference, automatic relations and grid snapping for `CreateCircleByRadius`.
The circle approaches the 20 mm seed depth, so those mechanisms are plausible.
No retained radius, preference or relation snapshot exists between creation, center constraints and diameter-dimension creation.
Consequently, a specific snap, relation or preference is not proven. The confirmed implementation defect is reliance on unguarded creation without explicit driving-value assignment.

## Repair and acceptance boundary

Creation now restores the prior `AddToDB` value on all exits, measures the initial radius, then assigns the driving diameter and rebuilds.
The `1e-8 m` strict comparison is unchanged. Diagnostics distinguish initial geometry from pre-drive dimension readback.
The local process regression preserves fractional inputs and variants; installed interop compilation checks the actual C# source.
All 209 selected Windows checks passed, and the three new cases passed through the shared shard planner and completeness report.
Those checks do not execute the native geometry solver.
The fresh two-case authoring plan remains held until no SOLIDWORKS process exists and the oracle owner releases the desktop batch.
Native acceptance and precise mutation attribution remain open. No production conversion claim is made.
