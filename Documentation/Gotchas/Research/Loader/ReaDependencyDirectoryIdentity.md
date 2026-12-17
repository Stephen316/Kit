# Copied REA dependencies require their directory identity

## Expectation

Copying the cached REA package and dependencies into an arbitrary directory can appear sufficient for offline execution.

## Actual behavior

Node resolves bare imports through directories named `node_modules`.
The first local adapter attempt used a different parent name and failed with `ERR_MODULE_NOT_FOUND` for `zod`.
Direct import of the copied dependency succeeded.
The adapter refused the failed provider process and emitted no successful receipt.

## Workaround

Preserve the `node_modules` directory name when copying the public dependency cache.
Keep the original cache and failed-run evidence.
Create a fresh operator binding after correcting the layout.
The [binding command](../../../../re/automation/LoaderEvidence/Bind.py) now checks this requirement before hashing or creating keys.
