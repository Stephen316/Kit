# Evaluate independent P04 capture requests

Use `PlanAdmission` with strict working cut findings and the pinned
validation profile. It uses the existing conditional comparison and
capture planner to select two validation cases outside the cohort jobs.
Use `EvaluateAdmission` to recheck an existing candidate pair.

Each case records the controlled blind depth, edited depth and absent
through-all depth prediction. The evaluator checks the candidate's edits
and variants against current exposure, cohort plans and owner claims.
It checks both capture planner revisions and the fixed owner allowance.

The existing ProgressCapture guard decides whether preparation can
produce a pending request for owner review. A feature hold leaves the
request empty even if both cases are disjoint. The report preserves
the supervisor and capture state.

## Offline verification

At revision `7c3880846f746fbcca80d4f23b525b10a09a75a9`,
the live registry and cohort plans showed two disjoint P04 candidates,
`solidworks:4442911591764b6d` and `solidworks:ac511b9d83c73b00`.
The automatic planner reproduced both cases and their plan digests.
It refused a changed working-source hash.

The guard reported the Run37 cut scope hold and zero active controller
attempts. The report exposed no pending request despite two configured
owner slots. No owner directory, ledger write, or native call occurred.

See the [scope-hold diagnostic](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Authoring/CutScopeHoldPrecedesActivity.md).
