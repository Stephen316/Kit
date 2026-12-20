# SOLIDWORKS shared insert families

The shared capture program builds ordered offset planes, sketches, shells, and
seed surfaces from recipe data. Marked selections can find a vertex by model
coordinates or select a surface body by its creating feature. Each insert checks
the feature type, definition values, rebuild status, and solid and surface body
counts. The owner plans separate training and validation cases when a recipe
declares driving controls.

Ten recipe targets use these capabilities. They cover lofted bend, rip, ruled
surface, surface flatten, surface knit, thickened cut, surface cut, projected
curve, projection split line, and fill pattern.

The [coverage census](../../../../re/automation/CaptureTools/FeatureCoverage.md)
gives each exclusion a source. The scope review restores obsolete and generated
part entries, plus documented part instances of hole series, bill of materials,
and live section.
See [feature type categories and part usage](../../../Gotchas/Research/Automation/FeatureTypeCategoryCanOmitPartUsage.md).

To check the registry offline, run `CompileCheck.ps1`, `Preflight.py --api-docs PATH`,
and `FeatureCoverage.py --api-docs PATH` from the capture tools directory.
Compilation printed `compiled`, preflight reported zero errors, and the owner
loaded all 183 recipes. Native capture, rebuild, and reopen remain pending.

See the [capture authoring guide](../../../Reference/Research/SolidWorksCaptureAuthoring.md).
