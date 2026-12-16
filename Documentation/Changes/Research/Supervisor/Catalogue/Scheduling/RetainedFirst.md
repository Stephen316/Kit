# Replay retained SOLIDWORKS evidence before capturing again

Automatic refill now chooses at most one case for each previously unplanned
feature, across recipe modes, parameters and revisions. It preserves the
reserved identities, recipe exclusions, native failure holds and source pins.
A restored guard parks unstarted sealed cohorts with duplicate scopes.
Mixed cohorts stay intact because their ledger jobs share sealed inputs.
The guard records these separately in `retained_feature_holds` and
`held_capture_batches`. Already launched work keeps its original owner.

## Offline workflow

Use the trusted guard snapshot, original plan directories and read-only
controller ledgers. In `re/automation/InferenceGrid/Authoring` run the
following with the locked research environment.

```text
python -B CheckEvidenceRefill.py PINNED_ROOT SNAPSHOT QUEUE_SELECTION
python -B ReplayRetained.py SNAPSHOT --reader-root SDK --output REPORT.json
python -B ReplayRetained.py SNAPSHOT --reader-root SDK --previous REPORT.json --output NEXT.json
python -B ReplayRetained.py SNAPSHOT --reader-root NEW_SDK --match REPORT.json --output COMPARISON.json
```

The check only prepares temporary plans. Replay visits one distinct case
per available scope by default. Set `--per-feature` to increase the limit.
Supply all earlier trusted reports with repeated `--previous` flags to skip
unchanged sample, capture and decoder results on the same reader revision.
Use `--match` alone for the [same receipt roster after a drain](../../../../../Gotchas/Research/Supervisor/CaptureGuard/ReplaySelectionAfterDrain.md).
Missing or duplicate receipts refuse the comparison. The report records the
matched report hash and each catalogue result hash.
A case includes every file in its original native bundle. Replay checks
receipt, result, input hashes and the exact archive roster, then runs the
public reader twice and compares the neutral JSON. Follow `actions` for the
next investigation, including scopes with no usable capture. A case error
does not interrupt other cases. Exit 1 signals rejected evidence, 3 indicates
reader gaps and 0 indicates no new replay failures, including an empty queue.
No exit code grants feature qualification or changes the board.

Use the [guard preparation procedure](EvidenceRefill.md) on the original
supported input. Only install during an idle, settled handover. For an
exception, record the missing observation, evidence already examined,
expected discriminator and stop condition in the owning register. Prepare
one explicit case through the existing `--authoring-cases` workflow on a
validated source revision under the native owner. Automatic refill never
generates follow-up variants to resolve a reader finding.

See [distinct cases and repeated scopes](../../../../../Gotchas/Research/Supervisor/CaptureGuard/DistinctCaseRepeatedScope.md).

## Verification

The pinned catalogue at `3d6f8f40a9668cae963b901f21a0d6f6f3556509`
prepared 9 qualification, 7 discovery and 3 holdout cases from the first
cohort snapshot, with no repeated feature, then stopped. History through
Run37 admitted zero further cases and held all six unstarted capture batches
in Run37. Both commands rejected a copy with a one-byte plan change.

Local integration reader `6b2ea3cb702829e80eee58ea18056c2850d2fca2`
combined the circle, rectangle and property changes. It replayed two
distinct cases from each of 19 scopes, 248 different archives, with zero
receipt errors. All remained unresolved. The original reports had 13,990
unresolved occurrences, the replay had 13,748. Two additional scopes lacked
eligible accepted cases. An isolated Run03 replay returned 3, then skipped
the unchanged result with a prior report and returned 0 with no new cases.

After Run36 settled with 30 completed jobs, a [concurrent offline replay](../../../../../Gotchas/Research/Supervisor/CaptureGuard/OfflineReaderDuringRestore.md)
blocked the initial guard restore. The next idle startup kept all 62 Run37
cases in their original six held batches, with zero eligible batches,
zero Run37 launches and the prior controller source pin intact. The
temporary drain marker was retired after checking the published status.

An exact replay after the drain recovered all 248 original source hashes
using reader `74a9db798fdbefb17d1cff86b1c42355948a1252` and produced
13,686 unresolved occurrences. All file records matched the independently
selected replay results for those inputs. Supplying a snapshot missing
requested receipts failed without a report. A later owner restart launched
no new work and reported failure from the preexisting Run34 no-progress
stop. The six held batches remained untouched.
