# Supervised projection advice on Windows

Check the [Windows executable path and tool isolation](../../Gotchas/Research/AdviceExecutable.md) before enabling advice.
The [subagent restrictions](ProjectionSubagents.md) still leave execution tools advertised.

## Operator setup

Use the existing research supervisor with a settled guard and a clean source
revision. Leave the configuration unchanged to keep recommendations disabled.
For an approved training decision, put [the advice configuration](ProjectionAdvice.md)
in `ProjectionAdvice.json` beside the supervisor settings. Keep the existing
campaign ledger, a limited cumulative authorization and all prior training
reports. Never include a private validation case.

For model use, add a `provider` object containing `path`, the absolute path
to the approved Codex executable, `sha256`, its lowercase file digest, and the required [isolation evidence](AdviceIsolation.md).
Use a trusted installation with an approved login. The command checks the
file before reservation, at dispatch and after return. It launches the
executable directly. These checks assume trusted directories and do not
lock the installation against concurrent replacement.

Set `projection_advice_sha256` in the supervisor settings to the raw advice
configuration digest. Review the resulting settings and supply their approved
raw SHA-256 separately. A configuration cannot grant itself approval.

```powershell
python -B re/automation/InferenceGrid/Authoring/SuperviseResearch.py $settings --approved-settings-sha256 $approvedSettingsDigest
```

Only two to sixteen eligible registered pairs can spend a call. The fixed
route is Terra 6.1 at low effort. An unavailable route holds the decision.
The supervisor records the recommendation or hold under `projection_advice`
in `Supervisor.json`. Read the linked decision and charge, not the separate
runtime advice counter. No recommendation schedules capture or validates a rule.

## Recovery

Check the [recorded command](ProjectionDispatch.md) when a decision fails replay.

Retain the settings, output and shared ledger across restarts. Completed
supervisor entries pin the decision bytes. Unfinished entries run the
[reconciliation check](../../Gotchas/Research/ProjectionAdviceInterruption.md).
Inspect `ProjectionAdvice.log` after a failure. A guard stop or pause observed
during a call marks the attempt and waits for the child. Already charged work
can finish. The provider timeout is 600 seconds. Shutdown has no overall
deadline. Preserve the charge even if no recommendation was published.

## Evidence

At `dee63045a5` the real Windows supervisor ran against a compiled local
stand-in. The unchanged exposed training report spent zero calls. A synthetic
unresolved pair selection spent one call across restart. Both the pre-launch
and post-output journal fixtures recovered with one total call each.
A stop during the simulated provider wait drained without a decision.
Disabled, paused, stopped, changed and unapproved inputs launched no provider.
No live Terra availability, native capture or independent acceptance was tested.

Use a limited authorization for model decisions. Keep the original journal and
[reservation binding](AdviceCharge.md) for restart.

Retain the [projection event transcript](AdviceEvents.md) for admission and restart.
