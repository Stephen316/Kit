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

Expected result: `Progress.json` drains with no held or missing comparisons.
Inspect the `typed/extrude-offset-start` coverage and its individual receipt files.
Retain failures and repair their exact sources. Do not edit prior evidence or relax acceptance.
Resume the same invocation with `--resume` only after preserving the original output.

This verifies retained source projections, not native output acceptance or general switch qualification.
The 95-candidate learner, source planning and independent gate remain unchanged.
