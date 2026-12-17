# The sketch manager has no three-point-circle method

The sketch manager exposes `Create3PointArc`, but the installed interop does not expose `Create3PointCircle`.
An initial compiler check rejected that method before any native application started.

Compute the circumcentre and radius from the three written recipe points.
Reject collinear points, then call `CreateCircleByRadius` with the computed geometry.
This authors the same circle without a UI command or copied vendor geometry.
The actual compile-only launcher subsequently compiled the corrected source.
Native authoring and saved readback remain unmeasured.

See [the capture change](../../../Changes/Research/Builders/SolidWorksSketchCapture.md).
