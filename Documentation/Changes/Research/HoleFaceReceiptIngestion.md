# Hole face receipt ingestion

Each verified hole support qualification `Receipt` now includes `face_identity_evidence`, an independently hashed envelope containing the face comparison and the role, case, owner claim, report, checkpoint and ordered source hashes it came from. The comparison targets the qualification recipe's `RecipeProfile`. Missing or ambiguous native face measurements remain held; the envelope establishes neither a cross-save identity nor a typed archive occurrence.

The existing frozen training and validation payloads do not include this auxiliary evidence, preserving their proof hashes and replay behavior. Replaying a receipt recomputes its envelope from the verified original report and source archives. Offline constructed-receipt checks verified deterministic envelope hashes, missing evidence, and source binding. No native capture was run.
