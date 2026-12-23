# Focused readers require bounded collections

The focused cut reader expects exactly two operations, the midplane reader
requires a unique matching `moExtrusion_c` feature, and the origin-chain
comparison requires one binary profile relation. Real working parts can have
more operations, a different or absent matching feature, no such relation, or
no Config-0 resolved-features stream. Unpacking a presumed singleton or using a
raw stream lookup obscures which condition failed.

Keep these cases held with the required count or stream in the reason. Do not
select an arbitrary item or treat the hold as a decoded feature. See
[focused reader scope holds](../../../../Changes/Research/Working/FocusedReaderScopeHolds.md).
