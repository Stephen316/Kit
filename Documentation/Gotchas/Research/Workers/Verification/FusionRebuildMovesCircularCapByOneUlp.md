# Fusion rebuild can round a circular cap station

Fusion 2706.1.17 opened a generated two-sided circular extrusion with the
cap at the expected station. The live `AgainstDistance` parameter read
`1.2625000000000002` cm, with its original `12.625 mm` expression.
Rebuild moved the cap from `-1.2625` cm to `-1.2625000000000002` cm.

In the original two-sided case, three vendor saves reopened successfully.
The strict SDK read each archive and preserved the expression. Its graph
differed at the driving value and five cap-coordinate fields. Each
difference was one binary64 unit in the last place in the SDK values.

Retain the measured physical comparison and the exact graph result.
Record the raw driver value and cap coordinate before and after rebuild.
A passing geometry tolerance leaves the exact graph result unchanged.

[Native values and exact SDK differences](../../../../../re/Fusion/LocalOracle/CircularSpanLifecycle/RoundedAgainstDistance.json)

The recovered held-out two-sided case reproduced the same six one-ULP differences in three native saves. [Held-out recovery and measured results](../../../../Changes/Fusion/Adapter/FusionHeldOutAgainstRecovery.md)
