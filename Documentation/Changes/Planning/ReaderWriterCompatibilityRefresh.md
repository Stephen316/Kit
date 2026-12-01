# Refresh combined reader and writer compatibility

The coordinator composed the updated shared, SOLIDWORKS and Fusion source revisions in an isolated verification checkout. The refresh includes constrained rectangular solid recovery, sketch direction ownership and public profile ownership refusal alongside the earlier staging, reader and CLI boundaries.

## Reproduction

The [machine-readable record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityRefresh.json) pins the three heads, ordered source deltas, complete result tree, runtime and exact test invocation. Start from its preserved previous composition, apply the recorded deltas and run the listed process and SDK integration cases with native Windows Python 3.14.6 and pytest 9.1.1. Set `PYTHONUTF8=1` and include the checkout's `src` and `Cli` paths in `PYTHONPATH`.

## Verification

All 152 checks passed in 175.09 seconds, with zero failures, errors or skips. The source tree remained `2e6c987c21639a6dcfd03e1a592767028b5c2a80` after verification. The JUnit SHA-256 is `8aba478aeef85951751da0b8a01069a9e632a460d3d78a102b6a5d46a8114f77`.

The [original 137-check record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/Compatibility.json) remains unchanged. This refresh verifies only the pinned composition and selected boundaries. It does not establish a merged revision, complete source semantics, native CAD acceptance or bidirectional public conversion. Later relevant source changes need applicable fresh checks.
