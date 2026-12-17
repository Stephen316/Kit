# Typed offset retained registry integration

Task: `A08b-AutoResolve-TypedRegistry`.
Owner: Codex implementation child, branch `codex/typed-offset-registry-integration`.
Base: #655 `a68c9f3b4e700495596940003ac437cea95048cb`, including #659 `e6f0959f93286507dbe687a89ccab652448fb58b` and #658.
Scope: independent typed comparison inside the retained registry replay.
Dependencies: unchanged Status.json, FieldCycle.json, registry, controller receipts, healthy controls and fresh-process checkpoints.
Exit: complete source-bound replay and configured current-head review on a separate scoped PR.
The parent owns project status, Run37 and independent cohort gates. No live vendor calls or shared capture mutations are permitted.

Use the pinned Python 3.14 environment. Choose an unused absolute output directory.
The typed SDK must be clean at the explicit revision and include #659.

```powershell
python -B re/automation/InferenceGrid/Authoring/DecodeRegistry.py D:/Cg27A/RuntimeGuard/DefaultResearch.json /unused/output --typed-offset-reader /clean/typed-sdk --typed-offset-revision e6f0959f93286507dbe687a89ccab652448fb58b
```

Add `--typed-offset-only` to execute the typed projection alone through the same receipt and resume pipeline.
Expected typed result: `Progress.json` drains with no held or missing comparisons.
The summary retains broader registry gaps and the command returns nonzero while these remain.
Inspect the `typed/extrude-offset-start` coverage and its individual receipt files.
Retain failures and repair their exact sources. Do not edit prior evidence or relax acceptance.
Resume the same invocation with `--resume` only after preserving the original output.

This verifies retained source projections, not native output acceptance or general switch qualification.
The 95-candidate learner, source planning and independent gate remain unchanged.

## Verified evidence

[Evidence.json](Evidence.json) binds the scoped replay at `e071cc555ab15d9ce2d710f5b4d920d055943a19`.
The unchanged source roster contains 58 cases, 580 saves and 58 checkpoints. All 1,740 fields match native readback.
The reader checks each owner twice. The flag occupies three absolute positions across the complete archive roster.
The two dependency investigations examined different discovery cases. Their union is 20 saves; the remaining 560 saves are independent of both investigations.
The summarizer verifies the exact prior report hashes and case, source and checkpoint sets, then compares every projected value.
The local scoped output remains at `D:/Cg27A/TypedRegistryOnly20261217`, bound by progress and receipt digests.
The first full run remains at `D:/Cg27A/TypedRegistry20261217`; it was interrupted after 48 comparisons and is not complete evidence.
The current full registry still lists P03, P04 and extrude-up-to as unsupported. These gaps retain a nonzero command exit.
Resume was invoked against the completed scoped output before evidence publication. It preserved the same progress digest.
PR CI, configured approval and merge-group acceptance are separate gates.
