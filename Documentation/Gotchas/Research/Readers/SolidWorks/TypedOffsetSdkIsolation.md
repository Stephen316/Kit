# Typed offset SDK isolation

The retained registry uses a pinned SDK that predates the axial cache correction.
The complete typed offset parse needs the corrected SDK for one retained source.
Changing import paths within an existing worker cannot select another SDK after Python caches its modules.

Use the explicit typed reader path and revision with `DecodeRegistry.py`.
The typed projection runs in a separate worker process. Existing projections keep their original SDK pin.
The replay identity includes the typed path and revision, so resumed receipts cannot silently change readers.
See the [comparison procedure and source-bound evidence](../../../../../re/automation/Acceptance/TypedRegistry/README.md).
