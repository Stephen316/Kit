# SQLite contention recovery

Delivery: [PR #561](https://github.com/TryUniCAD/Kit/pull/561), dependent on PR #554.

## Behavior

Controller requests retain their transaction while SQLite reports `SQLITE_BUSY` at admission or commit.
The total retry deadline is 90 seconds from store construction.
Each SQLite call waits at most 250 milliseconds before the retry loop checks that deadline.
The rollback journal, full synchronization, lease checks, owner checks, and attempt accounting remain unchanged.

Only store-version reads, journal setup, `BEGIN IMMEDIATE`, and an active transaction's `COMMIT` can retry.
The controller never replays a claim, result intake, artifact publication, or accounting operation.
Other SQLite errors and exhausted contention deadlines fail explicitly.
Existing lease and execution deadlines remain authoritative.

The CLI records SQLite error text, numeric code, and symbolic name on standard error.
The A03 adapter forwards controller diagnostics to the supervisor's standard error, including recovered contention.
Windows claim-helper failures retain SQLite details in their error response.
Keep both supervisor output streams when investigating failures.

## Usage and limitations

No configuration or schema migration is required.
Use the existing controller and supervisor commands with the repaired research checkout.
Apply runtime changes through the run owner's normal upgrade procedure.
This change does not deploy or restart an active run.

A lock that prevents renewal beyond the lease deadline can still expire that lease.
This change does not extend leases, bypass fencing, or retry ambiguous subprocess outcomes.
The existing asynchronous admission and lease-servicing implementation remains unchanged.

The historical crash log discarded the SQLite message.
It therefore cannot distinguish contention from another operational error.
The contention failure is reproduced and repaired in disposable stores.
The exact cause of the historical crashes remains unverified.

## Verification

The before-change sixteen-process reproduction held a writer for 33 seconds.
Thirteen claims failed with the historical `OperationalError; request not committed` wrapper.
The patched repetition committed all sixteen claims and completions, with exactly sixteen attempts.
An independent reader held a genuine ledger commit for 33 seconds.
The retained transaction committed its event exactly once and reported `SQLITE_BUSY: database is locked`.

The existing slow-admission process scenario passed with a nine-second native lease and a sixteen-second delayed claim.
All four new process cases passed through their actual integration wrapper in 192.55 seconds on Windows.
They use the existing complete-suite planner and shard path.
The existing Windows and macOS platform selections also include these cases.
No additional workflow or runner is introduced.
The additional selection passed five controller cases and failed three supervisor fencing fixtures on this Windows environment.
Two failed at worker phase PID assertions; the third imported the POSIX-only `fcntl` module.
No pass is claimed for those three fixtures.
See [the evidence record](../../../../re/automation/LedgerContentionEvidence.json) for final results and revision boundaries.
Hosted CI, configured approval, merge-group acceptance, and the original live failure remain separate gates.
The privately installed Python 3.14 CLI also passed controller initialization, status, and an idle supervisor run.
Executable revision: `a9d68b35c`; later task commits change documentation and evidence only.

## Related information

- [Controller guide](../../../Reference/Research/ResearchController.md)
- [Retry boundary gotcha](../../../Gotchas/Research/Controller/SqliteBusyCommitBoundary.md)
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html)
