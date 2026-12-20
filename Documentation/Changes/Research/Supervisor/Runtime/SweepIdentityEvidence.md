# Record sweep source comparisons separately

Inspect `profile_checks` and `path_checks` in the sweep reading or failed
insertion timing. Each non-null source has a runtime type, a list of the
recognized interfaces and parallel arrays of segment and curve comparisons.
A null curve entry means the segment already matched and the collector
skipped that comparison. The first two entries of each existing equality
array remain the feature and sketch comparisons. Subsequent entries keep
the original segment-first fallback, so the acceptance checks are unchanged.

The full capture source compiled. Managed interop doubles exercised
feature, sketch, segment, curve and unmatched sources. A segment match
left its curve result null. A segment result of 2 followed by a curve
match preserved both values and returned the original effective match.
The unmatched source returned three zeros. These checks do not establish
which objects a fresh native sweep will return or qualify the failed cut.
