# Typed revolution axis selection

Historical proposal: the later [revolve-cut evidence](../records/RevolveCutAuthoring.md) refutes mark-4 selection as a repair and records boss regressions. The consolidated authoring path uses profile-only selection. The native cause and current-revision acceptance remain open.

Task: B13-REVOLVE-AXIS-20261210. Owner: revolve-cut implementation agent.
Scope: research catalogue authoring only. Exit condition: current-source native canary acceptance for the cut and retained revolution variants.
Dependency: an idle oracle admitted through the existing desktop mutex. Delivery PR: recorded in the PR that introduces this file.

## Confirmed code and geometry

`InferenceGrid/Authoring/ReadCases.py::MakeCase` delegates written recipes to `CompileRecipe`, then `RecipeRules` and `RecipeProgram`.
The cut descriptor permits height 0.0001 through 9.9999 mm and strictly ordered radii within a 10 mm seed radius.
`RecipeProgram` generates a cylinder of radius 10 mm, height 10 mm, and an annular rectangular profile at radial coordinates 8 through 10 mm.
`BuildProgram` authors that seed on XY. `ProgramProfile` maps the XZ profile height to world z and creates a world-z construction axis.
For each observed height, the cut occupies 0 <= z <= h < 10 and 8 <= r <= 10.
Its intersection has positive volume 36*pi*h mm3. The remaining solid has positive volume 1000*pi - 36*pi*h mm3.
There is no geometric basis for rejecting these heights in `MakeCase`.

`RevolveProgram` selected only the profile at mark zero before `FeatureRevolve2`.
The [vendor API contract](https://help.solidworks.com/2021/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IFeatureManager~FeatureRevolve2.html) requires selection of the axis at mark 4 or 16.
The correction selects the profile's unique construction line at mark 4 before the existing feature call.
All four typed revolution variants use this method. The shape, extents, feature arguments, and permitted parameter domains remain unchanged.

## Observed failure and limits

The incident source revision was `3d6f8f40a9668cae963b901f21a0d6f6f3556509`.
The original four cut heights were 2.7535, 2.0959, 2.4795, and 2.9727 mm, all with radii 8 and 10 mm and angle 360 degrees.
Two later failing cuts had heights 2.1507 and 3.2467 mm.
Timing receipts show failure during baseline authoring at `Create typed revolution`, after a healthy leading control.
The associated null-return diagnostic does not record a vendor rejection code.
A later read-only timing inventory found 15 cut failures, with completed first phases for eight midplane, eight two-direction, and six thin observations.
These are observations, not counts of independent fully accepted cases.

Confidence: the missing documented axis selection is confirmed from source and API documentation.
Its causal sufficiency for this incident remains partial until the same cases pass a native comparison.
Do not report a proven vendor root cause or repaired CAD output from compilation alone.

## Acceptance

The existing process compilation and registered-interop compilation suites include the four incident heights and both height-domain endpoints.
These checks do not start a CAD application. Native acceptance remains pending.
Local verification: 202 checks passed in 272.89 seconds with Python 3.14 on Windows, using `CompileProcessTests.py` and `NativeCompileTests.py`.
The successful run used this checkout's `src` on `PYTHONPATH` and a fresh directory beneath the operating system temporary root.
Earlier runs failed at fixture permissions or the external temporary-path boundary; one compilation run caught a missing selection-manager cast, which was corrected.
Run the cut defaults, incident heights, held-out heights, and the three retained variants through the existing desktop catalogue admission path.
Keep the shared oracle mutex and fresh-process controls. Record bodies, volume, centroid, feature tree, sketch definition, dimension edits, and trailing control.
Preserve the sealed incident cohort, job definitions, source pins, receipts, and attempt accounting.

The original batch exhausted three unsuccessful attempts. Preserve its terminal failure.
The guard must not relaunch unchanged work without completed-job progress or generate another cohort without total completed-job progress.
A future non-cut cohort can isolate the failing builder without rewriting historical jobs.
A corrected source pin requires a separate stopped-guard handover with verified process custody and unchanged host fallback policy.
