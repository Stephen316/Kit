# Routine SOLIDWORKS cohort capture

New capture cohorts prepared by the combined guard use `document_reopen`. The guard verifies the selected desktop host pin, then writes a separate content-addressed host file. The planner seals one case per batch. A claimed worker owns one SOLIDWORKS process through the shared oracle mutex. An occupied desktop returns the job to `waiting_application`. Preparing a plan or waiting for decoder work does not start a routine owner.

The worker uses the configured recipe to save the baseline, close it, reopen it in the same process, edit driving parameters, rebuild and measure the saved variants. It checks the baseline hash and empty-document observations. The per-case native report includes the routine receipt and the unchanged original archive path and hash. The fresh verifier can locate that archive from `first.json` under the recipe directory using `first_save.file` and `first_save.sha256`. The adjacent `receipt.json` pins `measurements.json` through `measurement_receipt_sha256`.

Routine reports set `verification_mode` to `document_reopen`. The worker records `native_verified: false`. Routine observations cannot admit a variant or satisfy fresh qualification. Fresh canaries, qualification seeds and explicit fresh hosts retain independent process requirements. File-specific final acceptance requires a fresh measurement of the actual saved artifact.

## Verification

The offline process check `python -B re/automation/Operations/CaptureGuard/CheckRoutineCohort.py` prepared both modes through the catalogue CLI, verified the immutable derived host, and checked that routine evidence could not pass the native canary gate. This check starts no CAD process. Candidate-native execution and file-specific final acceptance remain outstanding.
