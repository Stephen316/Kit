# Native defaults for the SOLIDWORKS programme

The modern `kit run --root CHECKOUT solidworks` programme starts native catalogue authoring by default.
It uses `~/.kit/desktop/SolidWorksHost.json` when no explicit native host configuration is supplied.
Both installed paths in that desktop file must exist.
A missing desktop host fails before any catalogue child starts.

The programme writes a private `ProgrammeSolidWorksHost.json` inside its new run directory.
This copy selects `fresh_process` verification.
The operator's desktop host and saved run defaults remain unchanged.
The automatic settings enable authoring, native readiness, discovery capture, the three-value grid and 18 offline workers.
Explicit options replace these defaults, including equals-form values.
An explicit `--solidworks-host` retains its configured verification mode.
Document reopen observations remain separate from fresh-process acceptance.

Use the installed CLI containing the programme router and select a checkout containing this implementation:

```powershell
kit run --root $checkout solidworks
kit run --root $checkout solidworks --offline
```

`--offline` selects catalogue research without automatic native authoring.
It rejects native authoring and native host options.
It cannot run a source/depth desktop batch.
Pause, resume and stop retain their saved plan and do not discover another host.
The programme rejects `--offline --resume` before dispatch.
Use `--resume` for a programme you already started offline, or start a new programme with `--offline`.
Source/depth batches retain their existing defaults.
Older checkouts retain their existing catalogue route.
Explicit-root commands still bypass `RunDefaults.json`, including malformed presets.
The separate `kit research` commands retain their existing behavior.

## Verification and limits

Four process checks passed against a disposable revision-pinned catalogue child.
They cover desktop defaults, explicit host precedence, offline mode and missing-host refusal.
The desktop-host bytes remained unchanged and the private copy selected `fresh_process`.
Nine installed CLI process cases passed for programme routing, explicit-root spelling and malformed-preset recovery.
The real offline catalogue continued through multiple chunks and stopped through its durable control command.
Changed-path rationale policy checks passed for all three changed test modules.
These checks ran against implementation revision `c307264803814e45d9a15dff4157aff83c42b21b`.
Current-head remote CI and review remain pending.
No native application was launched for this startup repair.
This change does not establish CAD acceptance or resolve unavailable feature recipes.

Task `A08c-SolidworksProgrammeDefaults` is owned by Codex on `codex/explicit-root-run-defaults`.
It depends on [PR #468](https://github.com/TryUniCAD/Kit/pull/468).
Its exit requires startup process evidence, current-head CI and configured approval.
See the [owning register](../../../../Reference/Research/AutomationSteps.md) and [programme controls](ContinuousSolidworksProgramme.md).
