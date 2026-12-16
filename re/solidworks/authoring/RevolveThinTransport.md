# Thin revolution and exact edit transport

Task B13-REVOLVE-TRANSPORT-20261210. Owner: Codex implementation worker.
Scope: research authoring, stacked on PR #570. Native acceptance remains pending.

## Confirmed thin contract

`RecipeProgram` explicitly sets the thin side to `outward`.
`ExpectedRevolve` uses inner radius `radius_mm` and outer radius `radius_mm + thickness_mm`.
`ProgramProfile` draws the open line from `(radius, 0)` towards positive profile v on XZ.
Six incident controls instead measured radii 8 through 10 mm with radius 10 and thickness 2.
Their volumes equal `pi * (10**2 - 8**2) * height`, not the requested outward shell.

The [FeatureRevolve2 contract](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.ifeaturemanager~featurerevolve2.html) specifies `ThinType` as wall type and direction.
The [2026 enum contract](https://help.solidworks.com/2026/english/api/swconst/SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swThinWallType_e.html) defines one direction as 0, opposite direction as 1, and midplane as 2.
The builder passed 0 for the explicit outward request. It now passes 1 for that oriented profile.
The expected geometry and requested model remain unchanged.
The observed inward result establishes the old side; the documented opposite-direction value supplies the correction.
Confidence: contract mismatch confirmed; repaired native geometry partial until the canary runs.

PR #570 originally selected the construction axis at mark 4. The later [revolve-cut evidence](../records/RevolveCutAuthoring.md) refuted that selection; the consolidated path uses profile-only selection.
The old source produced nonempty inward thin bodies, so missing axis selection does not explain their radial error.
The combined axis and side behavior still requires fresh native measurement.

## Confirmed numeric boundary

Python `RecipeEdits.EditValue` computes `Current + max(abs(Current) / 20, 0.001)` in binary64.
For height 10.1507, the compiled requested edit is `10.658235000000001`.
The .NET Framework `JavaScriptSerializer` parses this token as `Decimal`.
`ProgramData.NumberValue` previously used `Convert.ToDouble`, producing `10.658235` on the deployed framework.
The same boundary maps `12.600209999999999` to `12.60021` and `12.441975000000001` to `12.441975`.
`ProgramPhases` records that converted request directly.
`ProgramEdit` subsequently multiplies millimetres by `.001` for the native API.
Neither unit-conversion order nor output serialization causes the reproduced first divergence.

The correction parses the decimal's invariant text as binary64 before unit conversion.
The actual capture serializer then preserves the compiled incident values exactly.
The process regression compiles the complete capture with registered interop, invokes its numeric reader and writer, and compares Python binary64 hex values.
It includes incident values and neighboring representable inputs.
No acceptance tolerance changes. Native bindings and geometry retain their independent checks.

Local verification: 209 checks passed in 343.78 seconds on Windows with Python 3.14.
The run selected `NativeTransportTests.py`, `CompileProcessTests.py` and `NativeCompileTests.py` through pytest.
The seven transport cases passed across actual Python and Windows PowerShell/.NET processes without CAD startup.
An initial test assertion incorrectly called `.hex()` on JSON integer tokens; converting those exact integers to binary64 corrected the fixture.
The legacy conversion was independently reproduced before the repair. Native acceptance remains unrun.

## Native and deployment boundary

The private canary includes the twelve first-batch cases, held-out thin and two-direction cases, and PR #570's cut-axis cases.
It requires an operator-allocated oracle boundary, no existing native owner, clean pinned source and a pinned host configuration.
The existing catalogue runner acquires `Local\KitResearchControllerOracle` and retains fresh-process controls and lifecycle receipts.
Preparation does not launch CAD, update a ledger, or alter the live guard.

Until native acceptance passes, exclude thin and two-direction recipes from new generated cohorts.
Midplane alone still exposes this transport defect with decimal heights; the old pin needs exact-transport preflight or a separately qualified fixed pin.
Two accepted midplane cases do not qualify arbitrary heights or a complete recipe family.
Preserve sealed cohorts, reserved identities, hashes, receipts and accounting.

After measured acceptance, prepare a new immutable checkout and record its full revision and source/configuration hashes.
Deploy only at an authorized idle or stopped-guard custody boundary under the combined-runtime procedure.
Never edit a deployed checkout or reseal an existing cohort against new source.
New cohorts select the new pin. Keep five workers, fallback to three after startup/attachment failure, and incident-only fallback to one.
Preserve mutex admission, fresh processes, staggered groups, memory/disk floors, supervisor ceilings and no-progress rules.
No automatic promotion after fallback and no live Run10 intervention are authorized by this repair.

## Retained outward readback

Case `5d9394fd3cd976d8` was measured on SOLIDWORKS 34.4.1 using source
`1e595671c23568966621e1e2fcc4f63b46c5d9fc`. Its baseline and fresh reopen
measured outer radius 12 mm and volume 1679.619839678185 mm? for the requested
10 mm inner radius, 2 mm wall and 12.1509 mm height. Both reported
`ThinWallType=1`. The [retained baseline and rebuild](ThinRevolveDirection.json)
are a subset of the hash-bound original measurement report.

The older verifier expected 0 and refused the baseline, rebuild and fresh
reopen. The readback repair accepts the measured type 1 for the outward recipe.
Offline replay passed the full measurement checker, including edit and restored
observations, variants and archive reopens. Both original control records
identify retained read-only measurements and record no new open call.
Fresh controls and held-out verification on the combined revision are pending.
