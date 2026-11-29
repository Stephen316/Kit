# Worker pins must satisfy the dependency cooldown

The webhook project uses the same seven-day dependency cooldown as the repository root.
A recent exact dependency pin can still make resolution fail.

On 2026-11-29, the pinned `workers-runtime-sdk==1.9.7` was only six days old.
Adding the missing cooldown correctly rejected that release.
The mature `1.9.6` release resolved successfully with the same worker tooling.

Keep the cooldown enabled and select a compatible mature release.
Regenerate the lock with the documented uv version.
Verify a fresh deployment bundle through real workerd before treating that dependency change as compatible.

See [the repair evidence](../../Changes/Review/SecurityAuditRepair.md) and [uv dependency cooldowns](https://docs.astral.sh/uv/concepts/resolution/#dependency-cooldowns).
