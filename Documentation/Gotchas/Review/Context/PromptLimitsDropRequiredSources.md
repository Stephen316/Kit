# Prompt limits can exclude necessary review context

The previous collector supplied at most eighty changed files, rejected snapshots larger than 160,000 bytes, and removed complete snapshots to fit a 900,000-byte prompt. Reviews consequently withheld approval for small functional changes with large registers or generated evidence. PR 397 exposed the file-count limit with hundreds of omitted paths.

Use the [complete immutable bundle](../../../Changes/Review/Context/CompleteReviewInputs.md) and restricted source reader for production reviews. Preserve all source identities and require host-verified read coverage before accepting a complete verdict. Do not raise the score, treat a cached approval as current review, or label unavailable evidence reviewed. Generated planning outputs still require exact trusted reconstruction independently of source availability.

For Colima container probes, use its explicit Docker context and place temporary bind-mounted fixtures inside an existing shared directory. The macOS per-user temporary directory is not shared by the default Colima configuration. This is a host setup limitation, not a substitute for native Linux queue verification.
