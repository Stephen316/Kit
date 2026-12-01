# Pytest imports unpackaged cases by basename

## Expectation

Process cases in different directories can share a filename when selected together.

## Actual behavior

The [macOS grouped gate at `6e2da255`](https://github.com/TryUniCAD/Kit/actions/runs/43673027349/job/132687037442) stopped during collection because both the existing supervisor suite and the new grouping directory contained `SupervisorFenceTests.py`. The files are in unpackaged directories, so the configured pytest import mode used the same module name.
No process cases ran in that job; source type checks did not exercise collection.

The [PR #272 merge-group plan](https://github.com/TryUniCAD/Kit/actions/runs/45185080106/job/137728464424) repeated this failure for `QueueDispatchTests.py`.
The application and shared-coordination directories both supplied that basename.
Collection stopped after discovering 7,758 cases; the shared dispatch scenario did not execute.

The [reviewer audit at `8227d854`](https://github.com/TryUniCAD/Kit/actions/runs/46200887416) repeated this failure for `PublicationTests.py`.
The new reviewer suite and the existing SOLIDWORKS research suite supplied the same basename.
Collection stopped with 8,211 cases discovered; the fourteen new publication process scenarios did not execute.

## Workaround

Give the new grouped fence module the unique basename `GroupedFenceTests.py`. Keep both test selections and every existing fence assertion.
The [grouped-session change](../../../Changes/Research/Supervisor/GroupedSmallFileSessions.md) records the current remote verification requirement.

The shared-coordination module uses `SharedQueueDispatchTests.py` to retain both dispatch scenarios in the complete suite.
Its process command and assertions remain unchanged.

The reviewer module uses `ReviewPublicationTests.py` to retain both publication suites.
Verify the repair through complete-suite collection and execution, not source checks alone.

The [PR #299 queue planner](https://github.com/TryUniCAD/Kit/actions/runs/46419290150/job/141849963224) failed on candidate `f7d9d0d59189f1e805847abbdccdec23f14c2729` because the saved-cuboid API and saved-corpus codec suites both used `SavedReadTests.py`. The API module now uses `SavedCuboidReadTests.py`; its cases and assertions are unchanged. Queue acceptance must verify complete collection and execution on the repaired candidate.
