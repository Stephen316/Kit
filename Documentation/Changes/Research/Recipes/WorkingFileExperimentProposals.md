# Working-file experiment proposals

`Independent/WorkingExperiments.py` joins a pinned working-file document to offline experiment plans.
It groups reader findings by typed native feature signature and finding reason.
Each group retains its individual source paths and evidence.
The result includes compatible planner candidates and explicit holds for ambiguous or unsupported routes.
It also retains findings that lack a typed feature owner.

Call `PlanWorking(ctx, document_bytes, receipt)` with an existing guarded planner context.
The reader revision must match the context pin.
The function calls the existing experiment planner and rechecks its guard.
`Build(document_bytes, receipt, plans)` accepts an already produced planner list.
The command accepts `--document`, `--receipt`, `--plans`, and a new `--output` path.
The output does not authorize capture or modify a guard or exposure ledger.
Planner candidates require their original admission checks and independent controls.
The working-file receipt does not identify an exact application build.
The output records that build as unavailable and retains the container version separately.
See [working file build identity](../../../Gotchas/Research/Workers/SolidWorks/Documents/WorkingBuildIdentity.md).

An offline process smoke read `PINZA DE COMPRESOR.SLDPRT` with reader revision
`9720dc03c23cef1c0e9fcf66135e49951fdd6976`.
The input SHA-256 was `223fb7a78a60b0f893ec8e4e91ff0df60587a87f592e5c15c56a8828f12cacb7`.
With an empty planner list, the adapter retained 39 grouped feature findings and 19 unowned holds.
This check did not exercise a live planner context or authorize native capture.
The learning loop and CAD acceptance remain unqualified.
