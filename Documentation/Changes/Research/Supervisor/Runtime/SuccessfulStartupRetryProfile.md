# Successful startup retries and capture profiles

## Behavior

Task `A08-StartupRetryProfile` prepares two changes on top of PR #597.
It does not deploy them or establish native crash recovery.
Its planning record and generated views preserve this bounded scope and the unfinished deployment stages.

Future startup exits retain their concurrency rung after exactly one successful retry of the same manifest and phase.
The receipt binds both process lifetimes and the schedule by path and SHA-256.
This explicitly loosens PR #582: a WER or CXPA signature is no longer required for this future classification.
Historical reclassification retains its existing signature requirements.

Repeated failures of one job, failed retries, missing identity, timeouts, resource stops, and unconfirmed exits still lower the ceiling.
Two observed startup exits within 600 seconds also retain fallback, including different jobs and observations across a guard restart.
The 600-second interval is an operational policy choice, not a measured crash-correlation interval.
Successful owned cleanup after attachment remains valid retry evidence.
The twelve-batch recovery ladder, memory reserve, source pins, and accounting remain unchanged.

The capture profile tool disables only the Marketplace startup DWORD for its recorded CLSID.
It requires separate capture and interactive account SIDs.
It records the original value or absence, host backups, candidate hashes, and the reviewed receipt hash.
Candidate hosts use the capture account's profile paths and check the account and setting before native launch.
The current host uses the interactive account, so it cannot receive this configuration as it stands.
No additional add-in has sufficient evidence for disabling it in this change.

## Usage and limitations

Use the [profile procedure](../../../../../re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md) for preparation, application, and restoration.
Use the pinned recovery installer only after bundle review and an operator-scheduled drained window.
The installer adds the new policy module before publishing the guard pointer and accepts the three recorded predecessor versions.
An interrupted upgrade refuses startup until resumed.

The Marketplace workaround does not disable built-in help or licensing code.
No dedicated capture account was provisioned during this task.
Successful profile application and restoration have not run against a dedicated account.
Disabling Marketplace has not been tested with SOLIDWORKS and is not a proven crash fix.
No canary, merge, live installation, or host migration was performed.

## Verification

Native Windows with the existing locked Python 3.14 environment:

- Shared-suite process wrappers: two passed, zero failed.
- Recovery child: 47 filesystem scenarios passed, including failed retries, restart persistence, legacy progress migration, repeat-window behavior, and the full recovery ladder.
- Profile child: three command refusals passed; startup registry state remained unchanged.
- Private installer replay: all three predecessor upgrades passed twice, interrupted publication resumed, damaged modules were refused, and baseline restoration passed.
- [Installer receipt](../../../../../re/automation/Operations/CaptureGuard/Boundary/PreparationEvidence/StartupRetryUpgradeReceipt.json) records the generated guard hash.
- Python steering, Black, Markdown formatting, and whitespace checks passed for the changed applicable files.
- Full-tree path policy reports an inherited 33-file directory at `Documentation/Changes/Research/Supervisor/Catalogue`.
  The #597 base already contains 32 direct Markdown files and one JSON file there; this change adds no file there.

Read-only CXPA evidence on 2026-12-14 records Marketplace loading in 6.86 seconds and 7.22 seconds.
Both sessions report `No user login detected`.
The [procedure](../../../../../re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md#retained-evidence) records archive hashes and the startup stack evidence.
These observations support a scoped experiment; they do not prove causation.
Current-head external review, remote CI, merge-group acceptance, and native acceptance remain outstanding.
The observed CI failure is reviewer process compatibility, where `CheckPlanBudget` reports `input_complete=false`.
Native project readback verifies In Progress, the responsible account, exact agent session, provider, delivery, and evidence.
The forge snapshot was refreshed for all 587 recorded deliveries.
Planning generation and freshness verification passed with the unchanged trusted planning generator.
This verifies regenerated output bytes; before-byte reconstruction and exhaustive generated-source review are not claimed.
