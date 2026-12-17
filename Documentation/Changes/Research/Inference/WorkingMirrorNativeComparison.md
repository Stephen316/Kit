# Working mirror native comparison

`MirrorWorking.DecodeRaw(source_path, source_sha256, reader_root, reader_revision)` decodes a pinned mirror source with the specified clean reader. It returns source-only fields and does not establish native acceptance.

`MirrorWorking.MatchRetained(source_path, source_sha256, store_path, baseline, build)` looks for that exact archive in the eligible retained mirror-body roster. It uses the frozen exposure registry and `SketchLengthTransfer.Preflight` to require training-only case, checkpoint, archive and resolved-stream ownership, then compares the decoded fields and ownership with that archive's own independent native reopen. A missing match remains held; changed source, non-training evidence or a different build is refused. This training comparison is not independent rule qualification or conversion acceptance. Run in a fresh process with the intended pinned SDK.

A fresh process decoded `mirror-body.SLDPRT` with SHA-256 `0b0ef39173928000c80edfc12b3e3a7aae85003b2ff41b7b73de576ed727de3b` and matched its own Run07 native receipt. It read source body `SeedBody`, owner `SeedFeature` and plane `Right Plane`. Scratch checks refused an incorrect source hash and a copy of the exposure store whose archive ownership was changed to validation. No native calls or shared-state changes occurred.
