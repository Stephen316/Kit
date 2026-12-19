# SOLIDWORKS capture API preflight

[Preflight.py](../../../../re/automation/CaptureTools/Preflight.py) checks C#
capture sources against extracted SOLIDWORKS API help and enum values read
from the installed interop assembly. It emits file and line locations, recipe
attribution, finding classes, expected values, and the supporting help pages
in `Preflight.json`. Argument counts and enum literals are checked on resolved
API receivers. Example differences, unresolved receiver findings, and
definition assignments in functions without `ModifyDefinition` are warnings.
Checker comparisons use enum domains traced from C# measurement properties.

The catalogue owner can opt into advisory logging or use `--preflight hold`
to skip recipe batches with attributed builder errors. See the [capture
authoring guide](../../../Reference/Research/SolidWorksCaptureAuthoring.md#offline-api-preflight)
for configuration and exit codes.

The scan follows static syntax and recoverable receiver types and measurement
keys. Reflection supplies enum values. The scan cannot prove runtime
selection, geometry, feature edits, or the meaning of a valid enum value in
a particular recipe. Unmapped findings have an empty recipe list.

## Verification

The standalone scan covered 168 registered SOLIDWORKS recipes, 108 C# source
files, and 62 checker files at the pinned base plus the preflight tool. It
reported three errors and 499 warnings. A zero-budget owner run in a temporary
directory held only the sheet base flange and tab recipes in hold mode.
Advisory mode held none. Both runs left the charge ledger empty.
