# Measure a held-out Fusion literal distance lifecycle

Fusion 2706.1.17 opened and rebuilt the sealed DisplacedFractional model in
two independent runs. Both runs measured the original driver expressions
and cap coordinates before rebuilding. One run edited the along driver and
the other edited the against driver. Each restored its driver and exported
both edited and restored archives, which reopened in fresh processes.
Independently authored native controls matched material, density and
appearance and bracketed the eight-process sequence.

The strict pinned SDK read all four native saves. The feature and parameter
distance values and the saved cap coordinates matched their expected
binary64 values. The native body bounding box moved separately by up to
two ULP at the upper cap, including on both native controls. Both restored
graphs differed only at the two linked material ID fields. Fusion added
the same `_Post2015` suffix to the appearance component of each linked ID.

This result covers one exact held-out model and its four native saves.
Exact restored graph equality and public conversion qualification remain
open.

[Native observations, save hashes and restored graph differences](../../../../re/Fusion/LocalOracle/CircularSpanLifecycle/LiteralV2DisplacedFractionalLifecycle.json) ·
[Fusion body bounding box behavior](../../../Gotchas/Research/FusionBodyBoundsCanDifferFromExactCapStations.md)
