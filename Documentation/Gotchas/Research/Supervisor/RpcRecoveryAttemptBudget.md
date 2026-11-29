# Unrelated retries consume overall attempt numbers

The RPC recovery limit permits one fresh owned-process recovery after a lost session.
An overall claim attempt number includes unrelated runner errors and shutdown timeouts.
Using that number as the RPC failure count rejects a first RPC failure after an unrelated retry.

Read the current generation and fingerprint's verified attempt receipts instead.
Count only recorded RPC exits without a signal or supervisor stop reason.
Keep the total job attempt budget unchanged.

The blocking review is [PR #381](https://github.com/TryUniCAD/Kit/pull/381).
The [repair entry](../../../Changes/Research/Supervisor/Catalogue/SolidWorksRpcAttemptHistory.md) records behavior and verification limits.
