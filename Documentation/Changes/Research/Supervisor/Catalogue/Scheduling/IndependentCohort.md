# Independent SOLIDWORKS cohort ownership

The completion supervisor can run the frozen rule selector, seal distinct
qualification and holdout batches, resume them through RunFeatureCatalogue
and invoke the independent verification gate. This is a Windows research
workflow for an existing deployment with a licensed desktop owner. Offline
decoding and field publication do not launch the application.

## Configuration

Run `python -B re/automation/InferenceGrid/Authoring/SuperviseResearch.py CONFIG`
using a clean pinned checkout. Place CONFIG beside the existing Status.json.
Use a separate supervisor output directory. Set `independent_cohort` to an
object with the absolute path `config`, the file's `sha256`, a new absolute
`output` directory and `mode` equal to `prepare`, `capture` or `resume`.
Preparation seals real controller stores without granting native availability.
Capture admits fresh native batches. Resume checks the saved plans, selection
and completed results before continuing an unattempted sealed batch.

The pinned owner configuration is a JSON object with these fields.

- `revision` is the clean supervisor commit. `supervisor` is the absolute
  existing frozen CompletionSupervisor.json path. `snapshot` and `deployment`
  are SHA-256 digests of Status.json and CombinedDeployment.json.
- `modules` maps every KnownStartupRecovery/Modules filename to its reviewed
  SHA-256. The deployed memory policy checks the measured reserve at selection
  and at launch. An expired memory wait holds the sealed cohort.
- `selector` and `selector_revision` identify a clean checkout containing
  RunRefill.py and IndependentRules.py. `store` identifies the persistent
  Exposure.sqlite3. `baseline` is its frozen rule identity.
- Positive `case_limit` and `batch_limit` bound the selection. Each mode
  must produce exactly one native batch. The controller handles retry
  accounting, ownership, leases and native checkpoints.
- Optional `prior_outputs` lists earlier cohorts in order. Each object supplies
  `path`, `selection_sha256` for Selection/Selection.json and
  `validation_sha256` for Validation.json. The selector reserves all prior
  assignments and restricts fresh work to previously assigned rules lacking
  enough independent observations. Use a selector supporting repeatable
  `--slot` and `--reserved` arguments.

## Recovery and evidence

Inspect Supervisor.json, Qualification.log, Snapshot.json and Validation.json.
The native owner checks pauses, active controller attempts, guards, exact
reader inputs and prior claims before launch. A started admission without a
confirmed result needs ownership review and cannot be reissued automatically.
An unchanged failed request stays held. A settled supervisor or a completed
capture job alone cannot establish qualification. Only an independently
verified rule may reach field publication.

The first live run at `adb879fcac` admitted six cases. The owner recovered
on `27abd8f357` after the selector checkout advanced, verified an identical
selection from the original commit and ran only the remaining two holdouts.
Five of eight cases were accepted. Three written edits lost precision during
JSON transport. Two independent hole cases qualified the diameter field.
Three other rules had one accepted case each. The slot-restricted follow-up
at `44d9fe917d` selected six fresh cases and excluded the qualified hole rule.
Whole-document and conversion acceptance remain open.

The follow-up returned 11 verified native cases.
The cumulative independent verdict qualified hole-simple, move-body, revolve-two-direction, scale-body.
The remaining 8 rules stay held.
Validation.json SHA-256 is `2380e0a116ef65f4c251ea771564b8e3b07860abd95dcd049ca256802b2a06a5`.
