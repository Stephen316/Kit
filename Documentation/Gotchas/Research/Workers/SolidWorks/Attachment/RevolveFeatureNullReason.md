# A null revolution gives no reason

## Expectation

When `IFeatureManager.FeatureRevolve2` cannot make a feature, the API reports why.

## Observed behavior

On SOLIDWORKS 34.4.1, every seeded `revolve-cut` case returned null.
The method gave no error code, and the worker logs recorded only `Create typed revolution`.
The installed API help lists no error output for this method.

An extra selection of the sketch centerline at mark 4 did not fix the cut.
The installed API help permits mark 4 or 16 for the axis.
With that selection, all eight cut cases still returned null.
The midplane and two-direction boss cases then failed with `Recipe binding must own a driving dimension`.
The thin case failed its body measurements.
Without that selection, the same three boss recipes wrote a receipt in 86 of 87 case directories from two earlier runs.

## Workaround

Do not add the mark-4 axis selection for profile sketches that contain one centerline.
After a null result, record the sketch, the selection and the bodies.
For a cut, also revolve the profile as a new body and subtract temporary copies with `IBody2.Operations2`, which does return an error code.
See the [failure probe](../../../../../Changes/Research/Workers/SolidWorks/Verification/RevolveCutFailureProbe.md) and the [evidence record](../../../../../../re/solidworks/records/RevolveCutAuthoring.md).
