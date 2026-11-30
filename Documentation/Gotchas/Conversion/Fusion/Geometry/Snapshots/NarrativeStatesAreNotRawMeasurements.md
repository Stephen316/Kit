# Narrative summaries do not bind raw measurements

Expected: hashing a raw receipt establishes that the audit's measurement values came from that receipt.

Actual: the earlier holdout audit verified the raw receipt digest and several metadata fields, then evaluated body and material values copied from the narrative index.
An index could disagree with the bound raw measurement while retaining matching stage metadata.

Evaluate `measurements.rebuilt` directly from the hash-bound raw stage receipt, including the single body's physical values and effective material bindings.
Keep index summaries out of the measurement decision and returned appearance-source fields.
Missing or malformed raw observations must refuse.

Evidence: [blocking audit finding](https://github.com/TryUniCAD/Kit/pull/313#discussion_r4734180062).
