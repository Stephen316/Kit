# Drive fractional recipe circle diameters

## Behavior

The SOLIDWORKS research author creates typed recipe circles with `ISketchManager.AddToDB` enabled.
It restores the previous setting even when creation fails.
This setting bypasses inference, automatic relations, and grid snapping during circle creation.
The author verifies the created diameter before it adds explicit center constraints.
It requires a driving diameter dimension, assigns the planned value in metres, rebuilds, and verifies the dimension.
The existing absolute comparison remains strictly below `1e-8 m`, without rounding.

## Usage

Use the existing `--authoring-cases` option with a fresh source revision and unused output directory.
The [research guide](../../../../../Tasks/ResearchCommandLine.md#verify-fractional-circle-authoring) describes the deferred native replay.
Use the [regression cases](../../../../../../re/automation/CaptureTools/Catalogue/SolidWorks/Regressions/CircleCases.json) to select the two original failures.
The cases retain the baseline, independent edits, inch units, YZ and XZ variants, and saved-file reopen checks.

## Cause and limits

The old path trusted the circle creation coordinates and only named and measured the resulting dimension.
It did not disable native inference or explicitly assign the diameter dimension.
The compiled recipes preserve `19.261 mm` and `19.672 mm`; the conversion to metres is correct.
The same native path accepted five other fractional diameters in the original batch, including `19.124 mm`.
The recorded failures contain no radius or relation snapshot before dimension creation.
Therefore, the precise native operation that changed the diameter to `20 mm` remains unproven.
See the [evidence record](../../../../../../re/solidworks/records/RecipeCircleDriving.md) and [gotcha](../../../../../Gotchas/Research/Workers/SolidWorks/Authoring/RecipeCircleInference.md).

This change repairs research authoring only.
It does not qualify a production writer or establish native acceptance.
Native replay is deferred while the live capture owns SOLIDWORKS.

## Verification

Local Windows process and registered-interop compilation checks are the requested implementation gate.
The process regression checks exact fractional values, typed profile geometry, dimension ownership, and all three variants.
Registered-interop compilation covers both failures and the passing `19.124 mm` control without starting SOLIDWORKS.
All 209 selected checks passed on Windows with Python 3.14.6 and the locked test dependencies.
The first attempt misplaced compiler output inside the checkout: 162 checks passed and 47 were correctly refused.
Those 47 checks passed after selecting a private temporary directory outside the checkout.
Execution logs are retained with the external repair report.
The three new cases also passed the shared shard planner, runner, and completeness report, with no reused results.
GitHub Actions is reported unavailable for this task; no remote CI success is inferred.
The deferred native plan must still pass creation, edits, restoration, reopen, geometry, and healthy controls.
