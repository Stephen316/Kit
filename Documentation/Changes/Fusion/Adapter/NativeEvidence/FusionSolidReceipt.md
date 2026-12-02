# Require measured Fusion solid-body observations

PR #406 retains each raw body's boolean `solid` observation when normalizing native oracle receipts. Strict SDK and CLI publication requires the literal JSON value `true` for every candidate and control body at open, rebuild, edit, restoration and fresh reopen. Missing, false, null and numeric values refuse publication before an existing destination changes. The research receipt ingress also treats missing or false opened/rebuilt solid observations as unhealthy.

Use the existing oracle receipt exporter with fresh raw stage records. No CAD application is introduced into conversion, and no donor bytes or format rules change. Unsigned observations remain the caller's trust decision. The existing retained receipts omit `solid` and remain ineligible; they are not upgraded with invented observations. Their pre-existing material mismatch also remains. An attempted normalization against raw byte pins found an edited ControlBefore mismatch, so no retained receipt was rewritten. Fresh independently bound observations are still required for native qualification.

Task `FusionSolidReceiptRepair`, owner jdharcourt through the current Codex follow-up, dependency PR #406 native measurement contract, delivery `codex/fusion-writer-native-measurement`. Exit is verified refusal of unsound receipts with existing controls preserved, current-head CI/review and native queue acceptance. No successful native writer qualification is claimed.

## Verification

On Python 3.14.7, all 32 public CLI process controls passed in 151.99 seconds. They cover false, omitted, numeric and null flags at both controls, candidate open/rebuild and all four edit/reopen states, preserving source, receipt and existing destination bytes. Restoring the unrepaired production gate makes the false-before control fail in 5.36 seconds because it reaches the later material check instead of rejecting the non-solid observation. The production source was restored before further verification. Existing material, mass, identity and driving-edit rejection assertions remain enabled with explicitly synthetic solid flags in test-only copies; retained native receipts are unchanged.

Twelve existing SDK and CLI receipt/material controls also passed in 27.30 seconds after source restoration. Full tracked-tree path policy and formatting passed. Remote CI, configured review and merge-group acceptance are pending. See [the omission gotcha](../../../../Gotchas/Conversion/Fusion/Measurement/SolidFlagOmission.md).

## Main integration path policy

The current main integration brought the API gotcha directory to 33 direct tracked files. The receipt precision note now lives under [Measurement](../../../../Gotchas/Conversion/Fusion/Measurement/FusionReceiptFloatNoise.md), preserving its content and receipt link. The full tracked-tree path check passed for 19,918 paths after the move; remote CI and configured review remain pending.
