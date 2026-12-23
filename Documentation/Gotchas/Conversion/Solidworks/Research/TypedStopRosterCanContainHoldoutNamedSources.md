# A typed-stop roster can include holdout-named sources

## Expectation

The typed-stop acceptance roster is a safe source list for a task that bans all
holdout files by name.

## Actual behavior

The recorded roster contains four paths whose names contain `holdout`. The
collector excludes registered holdout and quarantine assets and certain other
names, but does not reject every path containing that word. The roster's
non-reserved label therefore does not establish compliance with a stricter
name-based instruction.

## Workaround

Apply the task's complete path restrictions before opening any source, including
resolved paths and the index identities of excluded files. In the associated
investigation the initial replay was stopped when this discrepancy was found;
the incomplete run did not record per-source progress, so whether it had read a
holdout-named path cannot be determined. No result from that run was used.
See the [research entry](../../../../Changes/Research/Working/EndSpecIceTypedStopInvestigation.md).
