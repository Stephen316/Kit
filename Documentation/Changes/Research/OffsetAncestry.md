# Offset extrusion profile ancestry

The working reader can compare a rectangular terminal extrusion's profile
when the generic walk stops at a [mode-five start](../../Gotchas/Research/OffsetWalk.md).
Inspect `profile_object`, `profile_ref_offset`, `from_end_object` and
`extrusion_record` in the relationship evidence. The rectangle reader
must close the stream, and a fresh typed walk must reach the same operation
after the same completed sketch. Both walks must agree on object indices,
feature identities, boundaries, sketch support and datum references.
This path requires ordinary version 19000 format 4 and no unresolved
stream-order support. It does not change reserved projection scoring.

On reader `2db4199026dc3`, ten exposed offset-start training saves matched
their measured ancestry. The other 35 extrusion training saves preserved
their comparisons. Ten injected changes to mode, references, bounds,
identity or provenance all held. Reuse this check for ancestry only.
The operation's shape, independent accuracy and native conversion remain
unqualified.
