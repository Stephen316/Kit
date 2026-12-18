# Supervised hole support qualification cycle

`HoleSupportCycle.Run(profile, prepared)` advances one guarded qualification
capture or evidence recovery step in a fresh process from the pinned capture
worktree. `prepared` is the output of `HoleSupportOwner.Prepare`. The profile
must explicitly enable `automatic` and `qualification_only`, provide a fixed
positive capture budget and the existing owner paths, and its pinned guard config
must contain the same `hole_support_qualification_budget` and explicitly set
`hole_support_qualification_capture_authorized` to true. Missing opt-in or a
zero budget holds without starting native work.

The cycle reserves the immutable allowance and plan, charges each role before
calling the existing fresh-process catalogue batch runner, and validates and
pins its report. It freezes source-bound training exposure and model evidence
after the two training roles, then runs the two separate validation roles. Once
all four reports exist, it revalidates the frozen model and independent
validation before writing a non-publishing qualification proof. Each invocation
returns progress, held or qualified status; the caller must stop on held and
must not select a replacement plan for the same owner.

A charged role with no complete report holds for owner recovery instead of
being repeated. A complete report can be reconciled on restart without another
native call. Interrupted training or validation evidence steps also hold, and
completed evidence is revalidated on later reads. The fixed allowance is never
reset. This research result does not establish native conversion acceptance.

Offline verification covers disabled and unconfigured profiles and an isolated
synthetic owner guard with an interrupted charge; no native capture was started.
The positive capture and full qualification sequence still require separately
authorized native controls.
