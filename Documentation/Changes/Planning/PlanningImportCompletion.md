# Planning import completion

The organization project contains all 4,922 scopes from the saved planning inventory.
The native readback at 2026-11-27T23:51:21Z found no missing scopes, duplicates,
incomplete metadata or assigned Todo items. Recorded complete items were Done;
recorded active, checking or open items were In Progress or Done. The audit did
not compare every source status with its native status.
It recorded 141 In Progress, 4,752 Todo and 29 Done items.

The original importer stopped after a connection reset. One restart rescanned remote
identities before continuing and exited successfully. The final receipt binds its
inventory to BoardData SHA-256 `223946eba4fd5746204705753fe124c728e0bbfefacaf945bf623c243d1c8be4`.

Verified assignment mappings cover 121 tasks. The 48 unknown human mappings remain
explicit; no human owner was inferred for Hoplite. Runtime fields for the three
known planning scopes retain Local Codex and the actual parent branch/session.
Unclaimed future work remains unassigned.

The later cleanup run removed 473 exact historical forecast pairs and preserved 142 manual
or unknown schedules. No feature delivery dates were inferred. The unassigned view
uses native `no:assignee status:Todo` filtering.

See [the final receipt](../../Planning/FinalReceipt.json),
[the native audit](../../Planning/ImportCompletionAudit.json),
[assignment audit](../../Planning/AssignmentAudit.json) and
[forecast removal history](../../Planning/ForecastRemovalHistory.json).
These are dated external-state observations, not CAD acceptance, universal vendor
coverage or proof that every task is finished. Refresh live records before claiming.
Import completion is separate from PR review and merge-group acceptance.

## Fresh-main reconciliation

Fresh main added four campaign claims beyond the original receipt. The follow-up
imported all four and mapped the two active claims to their verified delivery author.
The 2026-11-27T23:58:09Z native audit contains all 4,926 scopes in that audited inventory with no
missing records, duplicates, incomplete metadata or assigned Todo items. Its two
status checks found no recorded complete items outside Done and no recorded active,
checking or open items outside In Progress or Done. It records 142 In Progress, 4,754 Todo and 30 Done. PR #392 is now recorded
as a merged delivery; broader feature qualification remains unchanged. Assignment
readback verifies 123 mappings, with no blocked mappings and 48 explicit unknowns.

## Preserved cleanup history

[The earlier receipt](../../Planning/ForecastRemovalEarlier.json) is retained byte
for byte from the original base, including its 115 removals, prior 502 and timeout.
[The later receipt](../../Planning/ForecastRemovalLater.json) independently records 473
additional removals. Its zero prior count describes that isolated run. The two
item sets do not overlap: [the history manifest](../../Planning/ForecastRemovalHistory.json)
records the 588 unique removal count and hashes both complete receipts. The final summary now
reports this cumulative total without replacing either run or its failure evidence.

## Cleanup checkpoint

`ClearForecasts.py` reads and overwrites `Documentation/Planning/ForecastRemoval.json`,
including on a dry run. This path is a mutable cumulative checkpoint, not an archived
run receipt. It is seeded with all 588 distinct cleared item IDs and scopes from both
immutable receipts, including the earlier prior-error history. Subsequent invocations
carry these lists and prior errors forward through the existing command. They do not
write either archived receipt or invalidate the history manifest hashes.

Run the existing command from the repository root:

```sh
uv run --locked python re/automation/Planning/ClearForecasts.py --token-file PATH
uv run --locked python re/automation/Planning/ClearForecasts.py --token-file PATH --apply
```

Omit `--apply` for readback only; both modes update the cumulative checkpoint. The
history manifest describes the two archived runs, not future cleanup totals. Before
publishing a later run, preserve its checkpoint under a distinct receipt filename
and extend the manifest with that receipt hash and deduplicated item counts. Never
replace either existing archive. Refresh live ownership and schedules before applying;
manual or unknown schedules remain protected by the existing exact-match checks.

[The complete revision-bound cleanup source](../../Planning/Evidence/ForecastCleanupSource.md)
supplies the unchanged command behavior for review. This is source inspection, not
a completed live smoke run or evidence of new project mutations.
