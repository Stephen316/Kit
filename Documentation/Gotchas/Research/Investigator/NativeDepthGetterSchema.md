# Native extrusion depth has two recorded shapes

Expected: every independent observation supplies `operation.kind` and `operation.depth1_m`.

Observed: the frozen collector records an `Extrusion` node with scalar `depth_m`, `end_condition`, and `both_directions`.
Its source obtains that value through `IExtrudeFeatureData.GetDepth(true)`.
The live 17, 29, and 43 mm captures had this shape.
The previous adapter therefore rejected valid readback controls.

Accept the explicit frozen getter shape for a unique blind, one-direction extrusion.
Continue to support the recorded canonical extrusion shape.
Reject missing, ambiguous, nonfinite, and unsupported observations.
Use the measured metres value as truth and cross-check the requested millimetres value.
Do not substitute the requested value when readback is absent.
