# Spatial sketch points

SW-AUTO-PIPELINE above #701. Run the [document job](DecodeJob.md).
Documents.json now includes spatial_points on applicable paired part entries.
Each sketch records a count offset and stream. Each point includes its slot,
entity, object index, coordinate offset and XYZ in metres and millimetres.
Named reference matches require a unique identical coordinate triple in
the counted array. Equal coordinates alone do not prove a constraint.

Two fresh readers compare pinned spatial records with paired document spans.
The [layout caveat](../../../../../Gotchas/Research/Offline/SpatialPointHandles.md)
explains why endpoint handles cannot identify these points.
Unsupported variants stay unqualified. The original model and unresolved
findings are unchanged. This research projection cannot authorize conversion.

[Evidence](../../../../../../re/automation/Acceptance/AssemblyCoverage/SpatialPoints.json)
covers two retained 58-part rosters with identical results, 455 point triples
in 42 sketches, 261 nonzero Z values and 150 matching named references.
A supervised assembly job returned its two parts with three spatial sketches
and held status. Digest, native coordinate, tag and count challenges passed.
The rosters reuse the same inputs and do not establish independent qualification.
