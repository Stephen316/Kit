# Segment counts survive when rebuilt curve access fails

On owner `caf4011e` in batch `194b49bd6f6e68fa`, the helix and composite
curve opened with zero errors and warnings. Both passed the as-opened
measurement before the mandatory unchanged rebuild. The broad stage label
`baseline_reopen` covers both measurements.

The helix reported one segment and the composite reported three after
rebuild. Both iterators returned zero items and the array was null.
Neither feature returned a body. The specific object was a reference
curve, which alone cannot supply the measured edges.

Check the measurement label and route results in `second-timings.json`.
Keep the case rejected when geometry cannot be measured. A count, input
definition or earlier successful reading cannot establish the rebuilt
trim, length and sample points. The cause of the access failure is open.
