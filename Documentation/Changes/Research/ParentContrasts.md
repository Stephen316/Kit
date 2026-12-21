# Discover missed parent switches

Run the offline comparison from a research checkout with Python 3.14.
Supply an unused output path and a clean, trusted reader checkout.

```powershell
python -IB re/automation/InferenceGrid/Authoring/Independent/ParentContrasts.py manifest.json C:/Reader contrast.json
```

The manifest holds `reader_revision`, the absolute scalar catalogue path in
`catalogue`, its `catalogue_sha256`, and `reports` mapping each recipe name
to the SHA-256 of its retained `structure.json`. Stage each report and both
baseline archives in a directory named for the recipe beside the manifest.
Use trusted, previously exposed training controls only. The command checks
report pins and archive digests against both file inventories. It does not
authenticate the original native session or update the exposure ledger.

The comparison uses named parent sets from both repeated saves. It pairs
matching build and collector contexts with one changed string in the
compiled inputs, excluding recipe identity and its digest. Both alternatives
must exist in the active feature inventory. The measured parent set must
replace exactly one name with the other. The decoded comparison uses explicit
timeline inputs. A matching switch alone cannot qualify the entire graph.

When the alternatives differ only in name, the SOLIDWORKS adapter swaps
their setup order and compiles proposal programs through the existing
feature insert descriptor. This tests whether creation order explains
the result. The report cannot authorize capture.
A change also present on a common parent remains visible but does not
generate a second experiment. See [parent attribution](../../Gotchas/Research/ParentSwitch.md).

## Verification

Two isolated runs with reader `2db4199026dc3fbc68c81fa218b1bed62eab7e1e`
produced byte-identical reports from five projected curve recipes and ten
retained archives. Two input changes produced three missed timeline
switches and four proposals. Each proposal changed only setup order in
the operation. A wrong receipt pin and an empty exposure roster both
failed without output. No proposal was executed in SOLIDWORKS. No rule
was published and no independent acceptance was measured.

## Projected sketch checks

The comparison runs the existing native measurement checker before using
a report. For block-based projected sketches, the checker verifies the active
plane and sketch owners, their supports and both copies of the curve's
parent list. Parent order may change. The structural registry checks
timeline links alongside sketch geometry on each reopened file. The
curve must reference the selected sketch and seed. Its support plane may
also appear on the curve because the native list includes sketch ancestry.
The selected sketch must itself reference the correct plane.

Each switch reports missing and extra timeline parents separately from
the switch outcome. These are literal inventory differences, including
possible inherited links. Challenge keys are now generated recipe IDs
with a digest suffix over the pair, owner, input path and source recipe.
Use `source_recipe` to look up the original. Inspect `skipped_challenges`
for inherited changes, duplicates and other ineligible cases. Regenerate
old offline proposals before using their IDs. Check the registration status on each fresh run.

The five retained reports passed the full read checker. Across 25 states
it accepted 25 reordered inventories and rejected 150 invalid mutations.
The structural replay held all five curve inputs and the incorrect support
in the plane A case. Two command runs emitted identical reports with
four proposals and two inherited skips. A synthetic switch retaining only
the changed names still reported the missing seed and plane. A second
input path retained four proposals across two recipes, with two exact
duplicates skipped. These checks cover exposed training data only.

## Registration and repeat prevention

Four reversed setup controls are registered for structural training. Run
the same offline command above. A challenge reports `registered_training`
and its `registry_plan` only after the written definition, structural
plan and recompiled program agree. An unknown ID stays `proposed_only`.
A conflicting registration stops the report. When the same inputs already
appear in the supplied training cases under the same capture context,
`setup_already_measured` identifies the earlier cases. This check covers
only that manifest. The registry still owns durable scheduling and retries.

For an authorized structural registry run, use `structure: true` and select
the four registered challenge IDs in `recipes` if restricting the roster.
An unrestricted structural run also includes them. These are training
controls. They neither reserve blind cases nor establish native acceptance.
The count grows from 198 to 202 recipes with no increase in feature types.
This registration concerns the structural registry, not feature-key routing.

Two offline replays with the original five reports produced identical
output. A disposable ledger selected all four plans, reused them on restart
and respected structural opt-in, holds and budget limits with zero charges.
Eight altered definitions or programs were rejected. Adding synthetic
reverse-order observations to the comparison suppressed all eight repeat
directions. No new SOLIDWORKS measurements were taken.

Keep [independent projection designs](ProjectionReservations.md) outside the training roster.

For authorized choices between registered pairs, see [bounded advice](ProjectionAdvice.md).

## Reversed training replay

The supervised batch `11352baf178e5e90` produced two saves for each of
the four reversed setups. The committed reader `2db4199026dc3` returned
only the seed for the curve in all eight. Comparing the four original
plane saves and four reversed plane saves, the reader always selected
the last framed plane. The wrong support moved from original A to
reversed B. The unique candidate word matching a plane ID followed the
native selection across all eight plane saves. The capture-tools trees
differed across orders. These training comparisons do not establish the
record owner, a general decoder rule or independent acceptance.

The reversed-only replay now reports four existing setups and two
inherited changes, with zero new proposals. The original comparison still
offers both registered pairs. This prevents a second reversal producing
a new ID for a control already present in the registry.

Compare the separate [typed support candidate](TypedSupports.md) on the same training inputs.
