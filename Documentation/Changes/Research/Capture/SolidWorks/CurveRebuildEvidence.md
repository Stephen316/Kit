# Retain curve readings when rebuilt geometry is unavailable

Inspect `curve_geometry_failure` in the failed phase timing receipt for
the measurement label, curve method, native count, attempted routes,
details and partial reading. On an unchanged rebuild failure the receipt
also carries the earlier `fresh_reopen` result for comparison. No extra
native calls, saves or retries are requested. Successful receipts retain
their existing shape.

The owner previously retained the outer exception text but lost the
successful as-opened measurement when the rebuild measurement failed.
The revised collector compiled offline against the installed interop.
Live capture of the extra evidence remains pending.

See [segment access after rebuild](../../../../Gotchas/Research/Recipes/Readback/CurveRebuildSegments.md).

A compiled timing replay used retained as-built observations as stand-ins
for missing as-opened readings. Both success receipts kept their original
shape. The helix and composite failure receipts retained both readings
and measured 23,962 and 20,091 bytes respectively, below the 1 MiB reader
limit. This verifies serialization only.
