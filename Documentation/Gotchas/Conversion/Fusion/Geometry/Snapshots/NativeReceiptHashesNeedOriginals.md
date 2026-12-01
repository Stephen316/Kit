# Native receipt hashes need original evidence

A receipt index was expected to make native lifecycle measurements auditable.
PR #318 instead retained twelve stage hashes, process IDs and summary values
without raw receipt paths or retrieval URLs. The local evidence index was
also represented only by a hash. Original storage could not be established
from the committed record or the searched local evidence locations.

A hash identifies bytes but cannot reconstruct them or prove the summary
matches the measurements. Preserve the historical index with an explicit
unverified status. Recover and audit the exact original receipts and their
bound inputs, or run a new controlled campaign and retain complete raw
artifacts under new identities. Do not synthesize replacement receipts from
summary fields or count offline readback as native acceptance.

[Historical index](https://github.com/TryUniCAD/Kit/blob/e5386f7ad018c361312b2107f088af199e1195f5/re/Fusion/GeneratedSnapshot/NativeLifecycleEvidence.json)
