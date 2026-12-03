# Bound Fusion SDK fixture paths and generated span bodies

Candidate `a6c5f1c6061b69fabb06827a24b32f465786baee` failed five first-party CodeQL findings.
Four path-injection traces start at the source-attribute SDK process launcher's arbitrary source and destination arguments.
They reach input alias checks, regular-file inspection and destination staging.
The fifth finding connects a general empty body tuple to an unconditional single-body unpack in span preparation.

The SDK fixture launcher now accepts one format selector from its two supported formats.
It uses fixed fixture filenames within the directory selected by the test process.
The launcher accepts no source, destination or directory path arguments.
The parent invokes its fixed script path with the installed interpreter and fixture directory.
Production SDK and CLI file-path behavior is unchanged.

Real process regressions retain exact generation, JSON custody and strict native refusal checks.
Two additional process cases reject path-valued mode input and extra path arguments.
They retain both the source document and a separate outside sentinel without creating an output.
All nine cases in the complete source-attribute directory pass in 31.65 seconds. The existing complete source-attribute modules already run in PR conversion-contract CI, so the new cases use that gate.

Span preparation now requires exactly one generated body before reading its payload.
Both supported planners already produce a part with one feature-owned body.
The explicit cardinality contract rejects inconsistent future output without changing supported archive generation.
All 12 existing asymmetric, symmetric, direct-finish and refusal SDK/CLI cases pass in 28.51 seconds.

The [source-bound receipt](FusionQueueCodeqlContracts.json) records the exact findings, original artifact hashes and local verification.
Black, steering, Mypy and Pyright report no findings for the repaired code.
The shared Pyright configuration also emits three unsupported-setting notices.
No CodeQL queries, severity rules, threat models, dependencies or exclusions change.
Fresh hosted review and complete native candidate scans and acceptance remain required.
Local verification does not establish a successful CodeQL rerun or native CAD acceptance.

See the [local-source threat-model gotcha](../../../Gotchas/Ci/CodeqlLocalSources.md).
