# Select successor capture recipes from measured acceptance

The successor-only guard patch prevents new cohorts from repeating recipes with recorded native rejection.
It reads completed native batch jobs through read-only SQLite connections.
Each connection uses a three-second timeout, fetches its rows, and closes before object-file reads.
Locked reads receive three bounded attempts.
Content-addressed result and report objects must match their hashes.

`SelectBases` requires three distinct accepted cases and zero rejected cases on the generation source pin.
Retries cannot multiply evidence, and a rejection on any retry remains a rejection.
All three catalogue modes contribute candidate recipes before filtering.
The successor retains its preferred mode when eligible recipes exist there.
Otherwise it selects a mode with measured eligible recipes and records that choice.
P05 stays reserved.
Thin and cut revolve stay held for separate fix-canary promotion; this patch provides no promotion or canary execution path.
This conservative temporary policy is stricter than [PR #572](https://github.com/TryUniCAD/Kit/pull/572).
Its cooperative per-batch gate remains separate and undeployed.

`PatchPassingGuard.py --guard <archived-guard> --sha256 <digest> --output <unused-file>`
writes a new candidate exclusively.
It refuses changed or ambiguous input and compiles the result.
The candidate retains [PR #573](https://github.com/TryUniCAD/Kit/pull/573)'s memory projection,
host failure ceiling, sealed-host preservation, and all launch controls.
No live guard, cohort, source pin, or ledger is edited.
The [deployment procedure](../../../../re/automation/Operations/CaptureGuard/SuccessorSelection.md)
requires a naturally idle, launcher-owned boundary.

Three shared-suite subprocess/filesystem checks passed with the operator's Python 3.14 environment.
They cover completed-store selection, source isolation, duplicate evidence, rejected variants,
tamper refusal, exact guard anchors, and existing memory/failure ladders.
The exact deployed guard also passed candidate transformation and compilation.
The unchanged pinned catalogue compiled 128 unique P02 successor cases after selecting qualification mode.
Discovery mode refused P02, so merely combining catalogue modes did not suffice.
Read-only observation across the guard's cohorts found P02 at 45 accepted and zero rejected distinct cases.
Thin revolve had zero accepted and 24 rejected cases.
These observations qualify operational selection only.
New generated dimensions, native successor acceptance, seven-worker recovery,
remote CI, configured approval, and merge-queue acceptance remain unproven.

Task `A08-CohortSelection` remains In Progress in the
[owning register](../../../Reference/Research/AutomationSteps.md#a08-cohortselection).
The production CAD support boundary is unchanged.
