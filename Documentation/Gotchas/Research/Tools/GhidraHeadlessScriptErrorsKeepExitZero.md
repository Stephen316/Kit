# Headless Ghidra can keep exit zero after a script error

## Expectation

A zero process exit indicates that every requested analysis script completed.

## Observed behavior

Ghidra 12.1.2 returned process exit zero after a targeted serializer script raised a decompiler timeout. The log contained `REPORT SCRIPT ERROR`, and no requested private output was produced. The failed query and its separate script status remain retained in the point-distance investigation.

## Workaround

Require an explicit terminal outcome for every requested target, assert the imported program hash, and verify expected outputs. Keep script refusal separate from process exit. Do not label a query successful from its outer exit code alone. The replacement bounded query recorded both individual completions and the exact script hash; the shared database stayed read-only.

See the [point-distance findings](../../../../re/automation/Acceptance/SketchG2Decode/Findings.md).
