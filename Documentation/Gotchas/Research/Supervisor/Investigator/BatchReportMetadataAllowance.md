# A native batch is not one inference record

The reader's generic metadata guard permits 200,000 values and 64 levels of nesting.
It was applied to the complete native batch, so four healthy twelve-case captures failed before decoding.
The retained reports contained 219,200–268,392 values at depth 18; each case was far below the allowance.

Use the native-report parser at both resident and replay boundaries.
It validates the envelope separately and counts each case from its original depth in the batch.
Keep the byte, identity, selected-case, finite-number and duplicate-key checks.
Raising the global allowance would hide the batching error and affect unrelated inference requests.

Tooling failures belong to the isolated tooling repair lane, rather than a model profile that can only edit semantic CAD adapters.
See [native report recovery](../../../../Changes/Research/Readers/Catalogue/NativeReportRecovery.md).
