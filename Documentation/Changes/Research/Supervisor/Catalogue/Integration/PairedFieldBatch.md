# Exhaustive retained field replay

Use the default [supervised roster](FieldRoster.md) with one successful source
per qualified slot. Keep Coverage.json beside the original Field receipts.
Use its trusted SHA-256, the same exposure directory and original validation
report. Run in a clean verifier checkout with the locked research environment.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/FieldBatch.py --revision VERIFIER_SHA --store STORE --validation Validation.json --coverage RUN/Coverage.json --coverage-sha256 COVERAGE_HASH --output NEW_REPORT
```

The command creates two fresh Python processes per rule. Both use the pinned
worker and SDK. Each receives the rule, archive bytes, archive hash and build.
The parent rechecks exposure ownership, replays the disjoint validation saves,
routes training inputs by feature structure and compares each registered field
with reopened native observations. Published seed fields must match exactly.
The report separates individual refusals from unqualified registry entries.
Exit 3 indicates either condition. A changed proof or failed worker can abort
without a report. Use a new destination for each invocation.

The [measured replay](../../../../../../re/automation/Acceptance/MeasuredSource/PairedBatch.json)
matched 5,449 field values on 2,905 distinct training archives from 404
checkpoints. The two revolve angles account for 5,088 values. All four
supervised seeds matched. A changed coverage pin produced no report.
The command returned 3 with eight unqualified rules and no refused training
reads. The retained batch supports learning, diameter and collision workers
on a single measured build. Training comparisons do not extend qualification,
verify complete models or establish conversion acceptance.
