# Retained start-offset ownership

Task: `A08b-AutoResolve-OffsetOwnership`.
Owner: Codex, isolated branch `codex/sw-auto-offset-reader`.
Base: PR #653 at `9b85cab40aee21cc0565127e44352662ab29ae31`.
Scope: offline typed start-offset ownership and deterministic retained replay.
Dependencies: retained Status.json and FieldCycle.json, controller receipts, independent native checkpoints, pinned SDK.
Project item: `PVTI_lADOFJcHKs4BtfoKzhSDbbY`, verified In Progress.
Native owner: unchanged; no vendor calls, ledger writes, capture admission or guard edits.
Exit: source-bound decoder results against reserved independent cases, or exact unresolved evidence, in a separate PR against #653.

The probe uses the existing complete rectangle Boss reader to reach the start display's return boundary. The following signed i32 belongs to `moFromEndSpec_c::getOffsetDir`, not `moEndSpec_c::getOffsetReverse`.

The parser must close the entire Boss and resolved stream, join its feature interval with public provenance, validate the dimension and its cached copies, and validate the i32 Boolean domain. Unsupported layouts remain outside this typed projection. A class marker or feature-relative candidate bit is insufficient.

Run the retained ownership replay:

```powershell
python -B re/automation/Acceptance/OffsetOwnership/Replay.py --status D:/Cg27A/RuntimeGuard/Status.json --reader /path/to/pinned-sdk --output /unused/output
python -B re/automation/Acceptance/OffsetOwnership/SummarizeReport.py /unused/output --output /unused/Evidence.json
```

It uses the same receipt and checkpoint verification as the [existing switch replay](../../../../Documentation/Changes/Research/Supervisor/Catalogue/Scheduling/SwitchCounterexamples.md). The first case was examined during discovery. All later cases remain independent of the fixed decoder. Each archive is parsed twice and compared with retained fresh-process readback. Unsupported layouts produce explicit unresolved outcomes. No native capture is invoked and no learned rule is enabled.

Full conversion and native output acceptance remain open. The old loader address `0x4bb900d0` is bound to the SOLIDWORKS 2025 image hash in `re/binaries/Manifest.json`; it is not a current-build address. See [the field finding](../../../solidworks/records/OffsetStartOwnership.md).

## Verified replay

[Evidence.json](Evidence.json) binds the source snapshot, FieldCycle bytes, SDK and implementation hashes to `.rescratch/OffsetOwnership/Report.json`. The complete report remains in this isolated checkout and contains every receipt, checkpoint, archive hash and typed owner.

The 58-case, 580-file replay verified 579 flags and offset distances. After the first discovery case, 569 of 570 files from 57 independent cases verified. Every archive was parsed twice with identical output. All three cases reserved by #646 passed all 30 saves here. The field moved among three absolute positions, demonstrating why a fixed absolute address is insufficient.

The observed `(offset_reverse, reverse_direction)` counts are `(false,false)=463`, `(false,true)=58`, and `(true,true)=58`. The missing `(true,false)` control remains an explicit qualification gap. No new capture was attempted.

One file remains unresolved: `extrude-offset-start-solidworks-edit-offset_mm-8.SLDPRT`, SHA-256 `a4f45fe99d0352cd046550db97b2156a92579f5eedb8accb01b123fd77a4e38b`, checkpoint `7d592e2b01488ac3f6de4f5b2ab1d07e62571b8dc2d7c6480085dcd0f0ae1471`. [Refusal.json](Refusal.json) records the real SDK failure at cursor 14836: `rounded depth copy agrees with parameter: got False, expected True`. This occurs before start-offset decoding. No fallback or weakened cache check was introduced.

Reproduce the swallowed SDK boundary diagnostic without changing source files:

```powershell
python -B re/automation/Acceptance/OffsetOwnership/DiagnoseRefusal.py --status D:/Cg27A/RuntimeGuard/Status.json --reader /path/to/pinned-sdk --replay /existing/replay --output /unused/Refusal.json
```

The diagnostic temporarily wraps the SDK's existing `TryRectBoss` call in its own process and restores it in `finally`. It records the actual `ArchiveError`; it does not change parsing criteria. Next work is the depth-cache discrepancy for that exact source and current-build start-direction accessor qualification. The general switch learner remains held at 95 candidates.

Documentation/source review was performed by Codex. Rendered documentation, independent reader evaluation and full language conformance remain unverified. Project SW-AUTO-PIPELINE remains In Progress.
