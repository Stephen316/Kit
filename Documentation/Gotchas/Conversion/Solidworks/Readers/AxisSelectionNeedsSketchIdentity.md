# Use the resolved sketch identifier for a boss axis

The saved `N_Axis` token names a direction on the selected sketch. The sketch
display name can be the same in different files even when its native ID changes.
Using that name as the neutral target leaves the selection unresolved.

Use the sketch ID from the resolved feature's numeric profile reference. Keep
the native query and record span as separate source evidence. See the
[boss direction reader](../../../../Changes/Solidworks/Inspection/Parts/SolidworksBossDirectionOwner.md).
