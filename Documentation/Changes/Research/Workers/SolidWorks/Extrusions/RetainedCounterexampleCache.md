# Restart retained extrusion counterexample searches

`CachedSelectCounterexamples` keeps a no-progress receipt in
`ExtrusionCounterexamples.sqlite3`. Use a task-owned directory with an
absolute path. Pass the compiler revision, reader revision, and capture
snapshot. The cache key also includes the training and exclusion tokens,
native build, fitted models, seed comparisons, and retained source identities.

If the same search already exhausted its evidence, the next process returns
`unchanged_no_progress` and keeps the examined tokens for holdout exclusion.
A changed input starts a new search. The cache stores neither learned rules nor
native captures. It checks receipt hashes and rejects conflicting records.

## Retained process evidence

Python 3.14.6 replayed run `20261217-204219-986514` at cache implementation
revision `b6802507dab0009b7b92d766d1337ef1c55ec033` in five processes.
The first process stored an exhaustion receipt against 50,836 training tokens.
A fresh process used the same receipt and returned `unchanged_no_progress`.
Removing one token in the replay arguments produced a different cache key.
The fifth process refused a receipt after the fourth changed its stored hash.

The replay read the existing exposure ledger without modifying it.
The altered hash test used a task-owned cache. No new native capture ran.
