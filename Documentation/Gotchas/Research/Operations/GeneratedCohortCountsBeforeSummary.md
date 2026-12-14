# Generated entries must be initialized before same-loop summaries

A generated capture cohort was expected to receive counts at the next loop refresh. The guard appended it during the current loop, whose final pending summary immediately accessed `entry['counts']`. The first automatic refill therefore ended supervision with `KeyError('counts')` while its existing owner continued.

Read the generated cohort ledger before appending it to live entries. The preparation publication boundary and the pending summary must be exercised together. A compilation check or host-selection smoke alone cannot detect this ordering failure.

See the [recovery change](../../../Changes/Research/Operations/GuardGeneratedCountsRecovery.md) and [focused regression](../../../../re/automation/Operations/CaptureGuard/CheckRefill.py). Preserve existing owners and immutable cohort bytes during stopped-guard recovery.
