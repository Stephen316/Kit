# Capture preparation can round decimal requests

Expected: a supplied decimal dimension reaches native parameter authoring with its requested digits.

Observed: converting `1.0000000000000001` to a Python float during holdout preparation produces `1.0`.
Converting that float back to `Decimal` in the capture script cannot recover the lost digits.
Distinct requested heights can therefore become equal before capture starts.

Preserve validated decimal text in the request and use it to construct the native parameter expression.
Convert separately to floats for native geometry coordinates and tolerance-based measurements.
This preserves request intent; it does not assert that the CAD application's solver retains arbitrary decimal precision.

Evidence: [PR #299 configured review](https://github.com/TryUniCAD/Kit/pull/299#pullrequestreview-6100386120).
