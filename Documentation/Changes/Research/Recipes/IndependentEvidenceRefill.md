# Independent evidence refill

## Behavior

The offline selector connects recipe discovery from PR #644 with the frozen independent rule gate from PR #650.
It prepares new authoring inputs for learned rules whose retained evidence is exposed.
It does not launch capture, change a live guard, reserve a native host or increase an allowance.

The selector reads the exposure database in a SQLite read transaction.
It checks the complete frozen input pins and current registry before and after selection.
Existing exclusions, native recipe holds, parked features and failed independent validation slots remain held.
Every planned identity and every exposed or previously selected normalized case remains consumed.
Each recipe has sixteen deterministic candidates per frozen baseline.
Each assignment requires two distinct candidates, including their independent scalar edits.
The existing authoring validator recompiles the inputs and the existing planner replays each emitted case file.

## Use

Use Python 3.14 and the existing frozen exposure database.
Keep the supervisor configuration read-only.
Choose an unused output directory.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/RunRefill.py --supervisor SUPERVISOR.json --store Exposure.sqlite3 --baseline BASELINE --output OUTPUT
```

The output contains `Selection.json` and one `MODECases.json` and `MODEPlan.json` pair per selected capture mode.
Pass every prior selection through repeated `--reserved Selection.json` arguments when preparing another batch.
Reservations remain excluded across baseline revisions.
The native owner must recheck the snapshot, source content pins, exclusions, exposure and allowances before accepting these inputs.
The owner retains its controller admission, attempt accounting and unchanged-input stop rules.
Do not pass a plan to a different source revision.

Exit `0` means authoring inputs are available for the owner.
Exit `3` means all requested rules remain held.
Other errors refuse publication.
An existing output directory is preserved.
`capture_authorized` remains false and `native_acceptance` remains `not_established`.

The callable is `SelectRefill` in `re/automation/InferenceGrid/Authoring/Independent/SelectRefill.py`.
Its arguments are catalogue, scheduling revision, owner snapshot, frozen record, baseline, exposure tokens, refused slots and reserved tokens.
Use the command for full frozen-pin validation and output replay.

## Limits and verification

Inputs are executable authoring requests, not measured native files or qualified decoder rules.
Boolean field edits still need independent native measurements and the complete frozen gate must pass after capture.
Keep missing builders, held recipes, native acceptance and production conversion requirements open.
The fixed pool stops without padding when its candidates are consumed.
A failed rule cannot receive replacements from another invocation.

Run the retained process verifier with the same supervisor, store and baseline arguments:

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/CheckRefill.py --supervisor SUPERVISOR.json --store Exposure.sqlite3 --baseline BASELINE --output VERIFICATION
```

It checks repeated process output, exposure exclusion, reservation exhaustion, failed-slot refusal and unchanged live inputs.
See the [retained evidence](../../../../re/automation/Acceptance/IndependentRefill/Verification.json) and replayable cases in that directory.
The recorded process run selected eight cases for four rules and kept eight other rules held.
Eight reserved batches consumed 64 cases before the next invocation returned exit `3`.
Native capture and independent qualification are pending.

Documentation was reviewed against source and actual command output.
Rendered review, representative-user evaluation and full standards conformance were not assessed.
