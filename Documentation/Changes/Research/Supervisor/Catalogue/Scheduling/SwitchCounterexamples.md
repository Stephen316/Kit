# Retained counterexamples for operation switches

## Behavior

`LearnSwitches.py` now searches retained discovery cases when an operation switch has several candidate locations.
It reserves the final three cases before searching.
Every searched case counts as discovery, including cases examined during ranking.
The learner never uses the reserved cases to choose a candidate.

The selector ranks cases by rejected candidates, distinct prediction groups, and a deterministic source identity.
Each selected case records its archive hashes, checkpoint, and candidate counts before and after elimination.
Contradictory candidates are removed.
Zero survivors produces a refuted hypothesis.
Several survivors remain held.
A unique survivor must pass the existing build, owner, independent checkpoint, archive, and Boolean control checks before publication.

The result records `discovery_cases`, `resolution`, and the actual number of independent `holdouts`.
`discovery_proof` identifies every examined case, checkpoint, and archive hash, including cases examined only during ranking.
`reserved_sources` records the independent receipt roster excluded from selection.
These records also accompany held results that publish no rule.
Held fields retain their `alternatives`, owner, scope, and next action.
These are research hypotheses, not confirmed format rules.

## Planning interface

`ExperimentPlan.SwitchControls(ctx)` reads the existing `inputs.switches` progress path.
The reader pin and source epoch must match the current context.
The planner returns these assessments:

| Status                          | Required next action                                                  |
| ------------------------------- | --------------------------------------------------------------------- |
| `retained_counterexample_ready` | Replay retained discovery cases with three reserved holdouts.         |
| `needs_loader_evidence`         | Recover a candidate after no match or complete refutation.            |
| `missing_native_capability`     | Add independently controlled operations to the reviewed native owner. |

The existing `Plan(ctx)` includes these assessments.
They do not dispatch capture or expand the native allowance.
Tangent propagation needs independent switch and nuisance edits, plus a measured tangent edge chain.
Offset reversal needs independent offset, direction, and sketch orientation controls.
The current numeric capture request cannot express these controls independently.

## Offline replay

Run the retained corpus through the existing pipeline with the pinned Python environment:

```powershell
python -B re/automation/Acceptance/SwitchCounterexamples/Replay.py --status D:/Cg27A/RuntimeGuard/Status.json --reader /path/to/pinned-sdk --output /unused/output
```

The status must reference retained controller receipts and native checkpoints.
Its directory must contain the matching `FieldCycle.json` for planning.
The output directory must not exist.
Repeat `--recipe` to select another retained recipe.
The default recipes are `fillet-constant` and `extrude-offset-start`.
Inspect `Report.json`, per-recipe `Result.json`, and `Plan.json`.
Keep these files with their source snapshot and implementation hashes.
The replay verifies the selected SDK path, unchanged result rosters, source snapshot, and authoring implementation hashes.
It also rejects an overlapping discovery roster and a stale planning epoch.

## Evidence and limits

On 2026-12-16, the offline replay used SDK `4a5b2156bb94a93b696080f55a1436f877cd62a3` and retained snapshot `4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.
Fourteen fillet discovery cases reduced 190 initial candidates to eight.
Fifty-five offset-start discovery cases reduced 180 initial candidates to 95.
Three cases per recipe stayed outside selection.
The existing direction switch passed 30 saves from three independent offset-start holdout cases.
Both requested ambiguous fields remained held.
Fillet holdouts remain reserved and unexamined because no candidate qualified for projection.
No live vendor operation, supervisor change, native conversion qualification, or production rule promotion occurred.

See the [retained switch ambiguity gotcha](../../../../../Gotchas/Research/Supervisor/CaptureGuard/RetainedSwitchAmbiguity.md).
