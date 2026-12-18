# Hole native face receipt comparison

`HoleFaceIdentityComparison.Compare(case, sketch_name)` consumes the ordered reopened samples of an already verified `HoleSupportLearning.Receipt`. It checks source hashes, common capture and build, native owner and face enumeration, unique selected faces, and observed persistent-reference tokens. It reports whether the first token appears in later enumerations and whether it is selected. Absent or ambiguous evidence is held. The caller must verify the owner claim and report before calling: this module does not authenticate a receipt or establish that a native reference is stable across saves. It does not identify a typed archive occurrence or authorize publication.

Offline process-boundary smoke checks exercised matching, changed, missing and ambiguous references with constructed receipts, and verified the Python module compiles. Native face identity collection has not yet been exercised in a live capture.
