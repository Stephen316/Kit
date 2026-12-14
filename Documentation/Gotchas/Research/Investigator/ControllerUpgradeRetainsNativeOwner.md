# Controller upgrades must retain the existing native owner

Expected: restarting from a new controller revision can use the existing private run directory.

Observed: the immutable manifest correctly refuses a changed controller revision.
Creating an unrelated run would lose direct access to an already owned native worker.

Update only the profile's `controller_revision` after its checks pass.
Authorize the exact previous revision with `run --upgrade-from OLD_REVISION`.
The new revision must descend from the old revision and preserve decoder source.
Native root, host pin, evidence, ledger, authorization, and other profile fields must remain unchanged.
The controller retains prior manifests, status, charges, and proposals.
It creates a separate source generation and reuses the original native state paths.
Owned capture handles appear in later model context.
Complete native captures cannot be repeated merely because decoding remains unresolved.
