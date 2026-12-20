# SOLIDWORKS registry feature coverage

Run the offline census against the extracted SOLIDWORKS API help and installed
interop constants.

```powershell
python re/automation/CaptureTools/FeatureCoverage.py --api-docs D:/KitRuns/SW-AUTO-PIPELINE/SwApiHelp
```

The [coverage report](../../../../re/automation/CaptureTools/FeatureCoverage.md)
lists documented feature names and recipe targets. Its JSON companion keeps
selection tokens, feature-data interfaces and candidate creation API links.
The census records 269 type entries. It counts 64 covered types across 168
existing recipes and 69 covered types across 173 recipes with configured inserts.
There are 95 uncovered types and 105 entries outside the part authoring scope.

The five new cases exercise dome, cosmetic thread, wrap emboss, radiated surface
and open sheet-metal hem. Each config names the reviewed insert member, argument
values in API units, marked selections and feature-data properties. The shared
builder reads back the type and definition, checks for body faults and uses the
existing definition editor for driving controls.

PowerShell compilation succeeded. The offline API preflight reported zero
errors and the owner planner loaded all 173 recipes from a temporary output.
The new cases still require native capture, rebuild and reopen evidence.

See the [capture guide](../../../Reference/Research/SolidWorksCaptureAuthoring.md).
