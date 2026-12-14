# Sparse runtimes need root fingerprint metadata

## Expectation

A clean Git runtime containing the SDK and automation can start catalogue decoding.

## Actual behavior

Git sparse checkout can exclude tracked root metadata while reporting a clean tree.
The public decoder fingerprint reads `pyproject.toml` and `uv.lock` in addition to
SDK files. Omitting either makes workers fail before decoding, even if capture
started successfully. Raising worker or memory limits cannot repair this failure.

## Workaround

Include `/pyproject.toml` and `/uv.lock` in persistent sparse patterns and restore
their pinned Git bytes. Run the runtime metadata preflight before dispatch, retain
failed receipts, and replay qualified captures through the existing recovery path.
Do not recapture successful controls or reset accounting.

See [runtime metadata preflight](../../../../Changes/Research/Supervisor/Runtime/RuntimeMetadataPreflight.md).
