# Automatic resolution of held SOLIDWORKS research reads

Extend [adaptive controls](AdaptiveControls.md) in a trusted, clean checkout.
Keep the SDK, inputs, receipts and worker settings pinned outside the checkout.
The research controller can now resolve a rejected depth projection, infer
a measured operation switch and revisit an equal-angle counterexample.
It cannot generate arbitrary recipes or qualify native conversion.

## Run and inspect

In the guard directory, extend the existing supervisor configuration as
`CompletionSupervisor.json`. Set `registry` and `catalogue` to true. Use
an existing empty output directory. Under `workers`, give each worker
its own root, revision, config filename and config_sha256, progress path,
lock, epoch receipts directory and snapshot. Set predecessor to the old
supervisor lock during handover. Preserve the capture owner's ledger.
Use scripts under `re/automation/InferenceGrid/Authoring`.

- Point `resolved` at ResolveHolds.py with the dimensions progress file
  as parent. CompileLengths.py compares named positions with reopened
  measurements and rejects candidates contradicted by controls.
- Use LearnSwitches.py for `switches`. Leave indistinguishable candidates
  held. A field without both observed states cannot establish a switch.
  The [retained counterexample selector](SwitchCounterexamples.md) searches
  discovery cases while reserving three independent cases for verification.
- Use DispatchEvidence.py for `experiments`. ExperimentPlan.py checks
  retained evidence first. The native owner admits only configured cases
  under its remaining allowance. Omit advice to disable model requests.
  Last-resort advice can rank unresolved evidence under the shared quota.
  It cannot approve a rule or expand the capture allowance.
- Use ReconcileExperiments.py for `collision` with experiments progress as
  parent. Set experiments to its output directory and controls to the two
  prior challenge roots. Pin the capture revision, host and reader. Replay
  the paired experiment and at least two disjoint previous challenges.
  Keep the original refusal and publish a separate proof.

Stage PrepareResearchSupervisor.py against the recognized launcher and
check the stop and digest guards before replacing it. Run the installed
launcher with the pinned Python environment. A repeat launch checks the
current owner. Inspect Dashboard.html, Catalogue.json and Rules.json in
the output. Run `python -B ResearchRules.py CONFIG KEY PART BUILD` in the
pinned script directory to read a registered projection. A changed parent
or invalid proof blocks use. Keep the prior launcher for rollback.

## Evidence and limits

On 2026-12-16 runner `cdbd03e0d` registered 11 research projections.
P03 and P04 recovered 510 measurements across 106 retained saves,
including 100 depth reads. Perturbing the mirrored copy rejected both
projections. Removing the parent holds in an isolated replay withdrew them.
Experiment `d1105b1dff36` recovered eight saves after three earlier groups
of 24 saves in total passed unchanged. The registered reader returned
1.2435645453384798 radians for both independently owned angles.
A second launch preserved the supervisor PID and all six capture claims.
A changed configuration failed the staged launch. No runtime advice was used.

The 585 scopes included 325 without recipes, 238 awaiting capture, 12
with retained evidence only and 10 partial reads. Tangent propagation
and offset reversal remained ambiguous. No production acceptance follows
from these counts.

[Switch challenge authoring](SwitchChallengeAuthoring.md) documents the bounded
executable requests for independent tangent and offset controls.
Offline preparation does not establish the missing native switch evidence.
