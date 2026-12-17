# Supervise frozen field coverage

Run from the clean verifier checkout with a separate pinned supervisor
supporting automatic field and build selection. Use the directory containing
Exposure.sqlite3 for STORE. Read the expected hash from the trusted owner
receipt and use an unused output directory outside both checkouts.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/FieldRoster.py --revision VERIFIER_SHA --supervisor SUPERVISOR_ROOT --supervisor-revision SUPERVISOR_SHA --store STORE --validation Validation.json --validation-sha256 VALIDATION_HASH --baseline FROZEN_ID --output NEW_DIRECTORY
```

By default the command selects the last save of the first retained case per
qualified rule. Add --all-saves to request every retained save for these rules.
This mode can be expensive because each read rechecks its independent cases.
Inputs are retained training archives. The supervisor receives neither slot nor
build hints. The caller checks published identities and values against the
reopened measurements. No capture is launched. The output contains research
archives and must stay outside distribution.

Coverage.json separates failed requests from unqualified registry entries.
Exit 3 means at least one of these lists is nonempty. Exit 0 applies to the
requested field roster only. Configuration or evidence errors may abort
without a report. A settled supervisor alone does not establish coverage.

The [measured default run](../../../../../../re/automation/Acceptance/MeasuredSource/FieldRoster.json)
matched all five fields on four inputs against native observations and a separate
supervised replay using verifier 967d2ba37d. Eight rules stayed unqualified
and the command returned 3. A changed validation hash failed before output.
The exhaustive option and native conversion remain unverified.
