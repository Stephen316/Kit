# Admit seven capture workers from measured group memory

The research capture guard can prefer seven workers for newly prepared cohorts.
Its startup failure ladder is 7, 5, 3, then one worker as a recorded repair incident.
Existing three-record policies retain their 5, 3, and one-worker behavior.
A feature rejection after attachment does not reduce the worker count.
Recorded startup failures survive restart and prevent automatic promotion.

The optional `expanded` host record selects seven workers.
The existing `parallel`, `reduced`, and `serial` records select five, three, and one worker.
Each record contains `path` and `sha256`.
All host fields except `desktop_workers` must match.
Fresh processes, group size one, staggered scheduling, and the bounded oracle wait remain required.

`BuildBudget` verifies hashed native utilization reports.
It divides each measured group peak by its observed concurrent native count and adds a 25 percent margin.
The largest resulting estimate applies to future admission.
`ParallelHost.select` chooses the highest affordable rung within the recorded startup failure ceiling.
Memory alone can select five or three workers, but cannot select incident one.
The projected free memory must remain at least 6 GiB.

The reviewed guard patch selects a host before sealing a new cohort at a native-idle boundary.
It checks live free memory again before launch.
Existing sealed cohorts retain their host files and source pins.
A changed memory condition never rewrites a sealed host.
After ten minutes of blocked memory admission, the guard records an explicit repair incident and remains observable.
Operator capture pauses prevent successor preparation, successor launch, and premature guard settlement.
This preserves separate native canary ownership.

The pinned desktop scheduler already checks live physical memory, commit headroom, CPU capacity, and staggered startup admission.
Its existing reserve is 2 GiB, so those checks do not replace the new 6 GiB projection.
This change leaves the native scheduler, native commit settings, and existing hard-stop controls unchanged.
The observed deployment has experimental per-process commit caps disabled; no active cap is claimed.
The [commit-cap setting gotcha](../../../Gotchas/Research/Supervisor/Runtime/NativeCommitCapsNeedOptIn.md) explains the distinction.
The [capture-pause gotcha](../../../Gotchas/Research/Supervisor/Runtime/CapturePauseAbortsOpenAttempts.md) requires an idle boundary before an operator pause.
The [waiting-application gotcha](../../../Gotchas/Research/Supervisor/Runtime/WaitingApplicationCanExitIdle.md) requires a fresh launcher identity before adoption.

The local filesystem and subprocess checks passed the old and expanded failure ladders.
They also checked exact memory thresholds, restart persistence, immutable sealed hosts, bounded memory incidents, and operator pause detection.
The patch compiled against the exact deployed guard source.
The shared complete-suite planner discovers the added subprocess case in
[HostLadderTests.py](../../../../tests/Research/Inference/Authoring/Recipes/HostLadderTests.py).
Two focused cases passed on native Windows with Python 3.14.
Seven-process native concurrency, free memory, and first-batch acceptance remain pending operational measurement.
These checks do not establish CAD conversion acceptance or merge-queue acceptance.
The separately owned [variant gate](https://github.com/TryUniCAD/Kit/pull/572) must rebase its runtime patch before combined deployment.

See the [supervisor guide](../../../Reference/Research/ResearchSupervisor.md#capture-guard-host-admission)
and [guard patch helper](../../../../re/automation/Operations/CaptureGuard/PatchSevenGuard.py).
