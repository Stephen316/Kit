# Operation-switch counterexample replay

Task: `A08b-AutoResolve-SwitchCounterexamples`.
Owner: Codex in the isolated `codex/sw-auto-counterexamples` checkout.
Base: PR #643, `f336665b163eb1f28090d6436c1aa3c98e74cbe4`.
Delivery: [PR #646](https://github.com/TryUniCAD/Kit/pull/646), implementation `e7556570c29efaa57bd54ffc35813ee61a8960c0`.
Scope: switch candidate elimination and experiment planning only.
Dependencies: retained native checkpoints, controller receipts, pinned offline SDK, and the existing research pipeline.
Native owner: unchanged and unused by this task.
Project item: `PVTI_lADOFJcHKs4BtfoKzhSDbbY`, coordinated by the parent integration owner.
Exit: a separate PR, source-bound corpus replay, honest ambiguity receipts, planning output, current CI and configured review.

The [change entry](../../../../Documentation/Changes/Research/Supervisor/Catalogue/Scheduling/SwitchCounterexamples.md) documents the process command and result schema.

`LearnSwitches.Discover(ctx, key, rows)` keeps its existing arguments and active-rule schema.
It adds `discovery_cases`, `resolution`, and full held candidate descriptors.
`discovery_proof` retains all examined source receipts, checkpoint identities, and archive hashes.
`reserved_sources` names the receipt roster outside selection without examining its bytes for a held field.
`SwitchCounterexamples.Resolve(rule, held, groups, predict)` returns `(rule, held, history)`.
`Rank` deterministically orders source-bound case eliminations.
`ExperimentPlan.SwitchControls(ctx)` uses the existing `inputs.switches` setting and adds assessments to `Plan(ctx)`.
No caller may treat an assessment as native admission or a confirmed decoder rule.

## Findings

Confidence: **not found** for both requested native Boolean owners.
The retained inputs refute 182 of 190 initial fillet candidates and 85 of 180 initial offset-start candidates.
The selector retains the hashes of the strongest counterexamples and their checkpoints.
The surviving candidates are indistinguishable within the discovery pool.
The existing direction projection remains independently checked.
No production support or native output acceptance follows from this offline experiment.

The later [typed start-offset ownership task](../OffsetOwnership/README.md) uses the complete SDK grammar to distinguish the authored start direction from these observational bit candidates. Its separate replay records verified typed cases and unsupported layouts. It does not enable a general switch rule or change this learner's ambiguity result.

## Replay receipt

[Evidence.json](Evidence.json) binds the implementation hashes, SDK revision, snapshot, selected counterexamples, and output hashes.
The completed replay is retained at `.rescratch/SwitchReplay03` in this task checkout.
It examined 14 fillet and 55 offset-start discovery cases and reserved three cases per recipe.
Thirty independent offset-start saves passed the direction projection.
Two missing-capability assessments were emitted and a stale source epoch was rejected.
The source and procedure review was performed by Codex. Rendered documentation, independent reader evaluation, and full language conformance remain unverified.
The live parent item remains In Progress. Its `Decoder evidence` field links this PR and the held-switch counts.
The attempted append to `Verification evidence` was rejected and preserved that existing field.
See the [project text rejection gotcha](../../../../Documentation/Gotchas/Research/Planning/ProjectEvidenceTextRejection.md).
