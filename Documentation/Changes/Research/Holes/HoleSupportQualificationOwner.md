# Hole support qualification owner preparation

`HoleSupportOwner.Prepare(plan, plan_pin, budget)` validates the frozen
qualification plan and produces four ordered requests without granting capture
authority. `Reserve` binds one durable allowance to the source revision, build,
snapshot, host, config, exposure store, output directory and request digests.
It uses the existing global owner lock and checks the owner guard, stop state,
settled cohorts, pinned worktree, host and exposure/claim conflicts. A zero
budget is nonmutating. The owner profile must set `qualification_only` and the
existing pinned guard config must explicitly contain a matching
`hole_support_qualification_budget`; the module does not change that config.

`Charge` precharges one role in training-then-validation order before creating
its exclusive full-normalized-case claim and admission. An interrupted charge
holds for owner recovery and cannot be repeated. Validation charging requires
an independently revalidated, pinned training model. `Complete` accepts a
fresh-process report only when its case, host, source and build match and its
archives pass the existing report verifier. The resulting role receipt matches
`HoleSupportLearning`'s input. This module never invokes a native capture and
its return values always retain `capture_authorized: false`; actual execution
requires a separately authorized owner and all existing guards.

Offline verification prepared the actual exposure-filtered plan, confirmed
zero-budget nonmutation, and confirmed the existing unconfigured owner is held
before any write. A synthetic isolated guard and SQLite owner boundary is used
for the reservation and interruption smoke; it makes no native call. The
complete captured-report path still requires future authorized native evidence.
