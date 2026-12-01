# SOLIDWORKS annular inner corner diagnostic

An observation-only collector ran the original 135° P05 input on
SOLIDWORKS 34.4.1.1011. Before explicit sketch constraints were added,
the rectangle had two corners on the revolve axis at world X = 0.
The requested inner radius was 1.75 mm. The outer corner at X = 7.25 mm
and the 9.5 mm height were present. The inner baseline corner selector
found zero matches. The collector stopped before completing the sketch,
revolve, or any archive.

The stock part opened and rebuilt before and after the probe in separate
owned processes. Both controls opened with zero errors and warnings and
measured one body at 881814.3482038013 mm³. The refused authoring process
exited normally. An earlier helper attempt stopped before selector execution
because its COM mass recalculate call treated an already evaluated Boolean
as callable. The diagnostic preserves both attempts separately.

See the [measured points and receipt pins](../../../../../../re/solidworks/measurements/2026/AnnularInnerCornerNativeDiagnostic.json)
and the [mixed-annular gotcha](../../../../../Gotchas/Research/Workers/SolidWorks/SolidWorksMixedAnnularBatchCanStopBeforeVerification.md).
