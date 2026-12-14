# Recipe circle coordinates do not drive a dimension

## Expectation

`CreateCircleByRadius` creates the exact requested geometry, and adding a diameter dimension preserves that value.

## Observed behavior

Two fractional extrude-up-to recipes read `0.02 m` after dimension creation instead of `0.019261 m` and `0.019672 m`.
Both failures repeat in the first principal-plane variant after the inch-unit variant.
The old authoring path did not guard circle creation with `AddToDB` and did not set the dimension value.
The same batch accepted `19.124 mm` through the same circle path and all three variants.

The [vendor API reference](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.isketchmanager~createcirclebyradius.html) states that `AddToDB` avoids inference, automatic relations, and grid snapping.
The retained logs cannot distinguish those mechanisms from a later dimension-creation mutation.
Do not describe the failure as proven rounding or a proven grid-snap event.

## Workaround

Create the circle with `AddToDB` enabled and restore the previous value in `finally`.
Verify its radius before adding constraints.
Require a driving diameter dimension and set its system value explicitly.
Rebuild and retain the original strict readback check.
Run the [fresh native regression](../../../../../Changes/Research/Workers/SolidWorks/Authoring/RecipeCircleDriving.md) when the exclusive oracle is free.
