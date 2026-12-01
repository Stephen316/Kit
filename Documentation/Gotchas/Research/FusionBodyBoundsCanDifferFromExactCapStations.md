# Fusion body bounds can differ from exact cap stations

Fusion 2706.1.17 reported an upper body bounding-box value two ULP above
the upper cap on a held-out two-sided circular document and both
independently authored native controls. The displacement was one ULP
after editing its along driver. The plane origin, rim center, and seam
vertex each gave the expected cap coordinate. The strict saved archive
read also retained the expected cap bits.

Record the body bounds as their own measurement. For exact cap checks,
measure the planar surface, rim and seam separately in the untouched
open and rebuilt states. Retain the saved archive checks independently
of these live observations.

[Held-out native and saved observations](../../Changes/Fusion/Adapter/FusionLiteralDistanceNativeLifecycle.md)

Two separately authored Target Blue controls also reported the
same maximum Z one ULP below the exact cap on both the ordinary
and precise bounding-box APIs. All explicit carriers agreed with
the driver. Preserve both bounds channels, alongside the exact
carriers and the resulting control refusal.
[Target Blue bounds observations](../../Changes/Fusion/Adapter/NativeEvidence/FusionDirectModernTargetBlueControlBoundsRefusal.md)
