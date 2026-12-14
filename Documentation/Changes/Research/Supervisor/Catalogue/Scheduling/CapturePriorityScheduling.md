# Prioritize native evidence capture while repairs run

Use `kit run --root CHECKOUT solidworks --capture-priority` to run independent native chunks while Codex processes sealed failures.
The programme keeps one native owner and one repair worker.
The repair worker retains the existing two-call concurrency and cumulative profile budget.
Provider failures, missing Docker and exhausted advice budgets block repairs without holding unrelated native work.
Capture priority removes the per-chunk case-count gate; the native lane can admit all ready cases within its normal time target.

Every repair reads an immutable, digest-checked catalogue snapshot and its content-addressed store.
The queue persists snapshot bindings and separate outcomes under `RepairQueue`.
Repeated snapshots and completed proposals reuse their recorded evidence.
Pause and stop drain native work and settle in-flight provider requests before releasing ownership.
Resume preserves the original capture source, profiles, receipts and call reservations.

For an existing paused programme, a newer controller can use the original pinned native checkout:

```sh
kit run --root CONTROLLER solidworks --capture-priority --native-root ORIGINAL_CHECKOUT --directory EXISTING_RUN --resume
```

Pause the original controller and wait for its native child to exit first.
`CapturePriorityController.json` records both revisions without changing the saved native plan.
`CapturePriorityResult.json` separates native progress from repair blockers.
`RepairQueue/Status.json` reports queued, finished and pending repair snapshots.

Add `--repair-source OLD/CatalogueResult.json` to investigate retained failures while native capture starts.
Add `--repair-state EXISTING_REPAIR_DIRECTORY` to reuse its proposals, cached decodes and call reservations.
The source report must retain its adjacent `Store`.
Stop its previous repair owner first.
The profile's cumulative limit includes calls already reserved in that same source-revision and profile scope.
Changing only the numeric limit does not reset those reservations.

A known resident-reader metadata-limit refusal can leave valid native captures and further native jobs queued.
Capture priority preserves that failed report and can continue those independent native jobs.
Recovery requires the matching observed child exit, original receipt, exact published report and clean reader exit.
The original failed receipt stays unchanged; a separate recovery receipt binds the retained snapshot.
The metadata limit and final failure status remain unchanged.
Unknown reader failures, memory failures and missing source evidence stop this recovery path.

Native capture remains finite and uses registered recipes, controls and resource admission.
No ready safe work, failed controls, an unavailable application, pause or stop can leave SOLIDWORKS idle.
The mode does not invent experiments, skip required controls, apply model patches or treat project-board status as native acceptance.
A fresh controller does not import historical captures automatically.

## Verification

Process coverage starts the public CLI with independent native and provider protocol processes.
The provider waits for the second native child before responding, proving that repair latency does not hold capture.
The scenarios cover a saved historical catalogue, fresh failures, provider failure, resume and a one-call cumulative budget.
Additional process scenarios cover a legacy failed chunk and refusal to continue an unclassified reader failure.
These checks use controlled protocol peers and establish scheduling behavior, not CAD semantics or vendor acceptance.
All seven capture-priority scenarios passed at `bebc24d3fd90f6c10c9085bdf458c1447f8bd131` in 137.038 seconds.
All four existing serial-repair process cases passed at that revision in 76.581 seconds.
The user explicitly authorized local execution after GitHub rejected the shared audit because repository Actions were disabled.
The network-disabled Linux image used Python 3.14.10 and Git 2.47.3.
The [evidence record](../../../../../../re/automation/Acceptance/CapturePriority/Evidence.json) retains the passing reports and initial fixture-state failures.
These process runs made zero live model calls and launched no CAD application.
Full current-head CI, configured approval and merge-group acceptance remain unavailable or pending.

The motivating desktop run recorded 34 completed model calls and no patch proposals before native capture began.
The retained profile had selected a historical catalogue as a synchronous prerequisite.
This observation establishes the scheduling problem, not acceptance of the changed controller.
