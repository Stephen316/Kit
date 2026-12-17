# Retained axial depth cache correction

Task: `A08b-AutoResolve-DepthCache`.
Owner: Codex implementation child, branch `codex/depth-cache-decoder-gap`.
Dependency and PR base: #658, `35954ded9ffb88d8bb28ae14cee16a484c5cb899`.
Delivery: [PR #659](https://github.com/TryUniCAD/Kit/pull/659), targeting the parent branch.
Scope: resolve its one depth-cache refusal, retain strict corruption refusals, replay exactly its 580 archives.
Project item: `PVTI_lADOFJcHKs4BtfoKzhSDbbY`, live Status verified In Progress.
Exit: complete receipt-bound replay, native-value comparisons, integration mutation refusals, scoped PR and configured current-head review.
Broader SW-AUTO-PIPELINE remains In Progress. No shared planning, supervisor, guard or ledger edits. No live vendor calls or merge.

## Reproduce

Use the pinned Python 3.14 environment and retained controller data described in [the parent procedure](../OffsetOwnership/README.md).
Keep its original complete `Report.json` and the clean SDK checkout at the reader commit from `Evidence.json`.
Choose unused output paths. The original source snapshot and FieldCycle must match the previous report.

```powershell
python -B re/automation/Acceptance/DepthCache/Replay.py --status D:/Cg27A/RuntimeGuard/Status.json --reader /path/to/clean-sdk --previous /path/to/original/OffsetOwnership/Report.json --output /unused/depth-replay
python -B re/automation/Acceptance/DepthCache/Summarize.py /unused/depth-replay/Report.json --output /unused/Evidence.json
```

The replay uses existing receipt, archive and fresh-process checkpoint verification. It requires the complete original roster and exact source hashes.
Each source is parsed twice through the complete typed rectangle Boss path. The probe temporarily records existing reference and cache returns in its own process and restores both functions in `finally`.
It changes no values, exceptions or acceptance criteria. The completed Boss interval must match public feature provenance.
Depth, start offset and reversal must equal the independent native operation. Healthy controls and source receipts remain mandatory.
If any check fails, retain the failed output, inspect that exact source and repair the decoder. Do not remove a case or update a baseline to pass.

## Correction and evidence

The first cache is `moDisplayDim_c.BreakValue`; the second is a distinct `CacheValueArray` element.
The first can contain the distance between rounded witness endpoints. It need not have the same bits as the authored parameter.
The decoder now requires exact equality with the parameter or an independently checked axial endpoint subtraction.
The latter requires a signed unit basis vector, equal lateral coordinates, positive aligned displacement and an exact forward or inverse endpoint construction from the parameter.
The second cache must still equal the parameter exactly. The strict non-roundoff path is unchanged.
No cache value becomes a driving parameter, and no numerical tolerance was enlarged.

The [source-bound finding](../../../solidworks/records/AxialDepthCache.md) records the loader ownership and arithmetic.
[Evidence.json](Evidence.json) contains the completed replay summary and the formerly refused source's native and typed observations.
The final report remains in `.rescratch/DepthCacheRelocated/Report.json`, bound by its digest.
The discovery case is the one containing the known refusal. All other 57 cases, 570 saves, are independent validation.

The committed [native fixture](Inputs/OffsetCancellation.SLDPRT) has the exact refused SHA-256 from #658.
The shared test suite discovers `tests/Convert/Integration/Solidworks/DepthCache/DepthCacheTests.py` through the existing queue planner and shards.
Its complete-archive and public-reader checks include 12 malformed cache, endpoint and vector contrasts, including matching nonfinite words.
Local authorized verification passed all 13 integration cases. Remote PR checks, configured approval and merge-group acceptance are separate gates.

The full retained roster passes: 58 cases, 580 archives and 1,160 displays. All 505 nonidentical first caches match exact endpoint subtraction.
The final source includes the helper's move into `Resolved/Depth/` to retain the 32-file directory limit. Its arithmetic is unchanged.

Native output acceptance, the missing reversed-offset/forward-direction control and general switch qualification remain open.
The 95-candidate switch learner and all source capture controls are unchanged.
Source documentation review was performed. Rendered review, independent reader evaluation and full language conformance remain unverified.
