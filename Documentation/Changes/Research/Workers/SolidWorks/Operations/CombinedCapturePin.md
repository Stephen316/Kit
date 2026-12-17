# Combined shutdown and circle capture pin

## Behavior

The combined research candidate retains the shutdown repair from PR #564 and the exact circle driving repair from PR #565.
Its implementation revision is `3d6f8f40a9668cae963b901f21a0d6f6f3556509`.
The separate checkout is `D:\KitRuns\Combined3d6f8f40a`.
Existing pinned checkouts remain unchanged.

Run06 contains the three failed circle parameter cases from Run04.
Run07 contains the same 128 sample definitions as the unstarted Run05.
Both cohorts were prepared through `RunFeatureCatalogue.py` without native admission.
The existing priority scheduler supplied their priorities.
No existing cohort configuration or ledger was edited.

## Operation

The deployment uses a separate `RuntimeGuard\GuardCombined.py` and a new deployment receipt.
The guard verifies the source revision and plan and configuration hashes before launch.
An adopted Run04 supervisor retains its original source, process identity, queue and logs.
New cohorts and future refills use the combined source.
Native admission, memory limits, cohort progress checks and the no-progress stop rule remain enabled.

Retain `RuntimeGuard\CombinedPreparation.json`, the cohort receipts, the guard smoke report and `D:\KitRuns\RepairResults\CombinedPin-sol.json`.
Those receipts record commands, results, hashes, process custody and unresolved acceptance.
The [guard startup gotcha](../../../../../Gotchas/Research/Workers/SolidWorks/Operations/GuardDeploymentSnapshot.md) explains why changing the old deployment file cannot switch a running guard.
The [Windows launch gotcha](../../../../../Gotchas/Research/Workers/Windows/WmiDynamicProcessCreate.md) records the failed dynamic WMI call and successful CIM launch.

## Evidence and limits

Both circle commits applied to the deployed shutdown implementation without conflicts.
The adoption wrapper passed a smoke check against its own real Windows child process.
All three previously reported Windows supervisor failures reproduced on both the combined candidate and unchanged base `218701b09e38ac8832d59273a0183dc17b3a5c55`.
The retained reports show the same worker-entry assertions and unavailable `fcntl` import.
All 226 selected Windows process, compiler, source-pin, transport and shutdown checks passed in 546.87 seconds.
The guard adopted the original Run04 supervisor, process 40472, without a replacement capture launch.
Run04 retained four pending capture batches at the handover observation.
The new guard selected Run06 and Run07 in place of Run05 and retained the combined source for future refills.
Native acceptance has a separate result in the deployment receipt.

The operator authorized local Windows verification as the deployment gate while GitHub Actions was unavailable.
This does not waive remote PR checks, configured approval or merge-queue acceptance.
Native circle measurement and clean first-batch shutdown remain pending until Run04 releases the serialized oracle.
This operation does not establish portable CAD conversion acceptance or broaden production support.

The planning views were regenerated and checked after adding the combined task and the circle repair's missing explicit task definition.
The [planning identity gotcha](../../../../../Gotchas/Documentation/PlanningProseScopeLinks.md) records the original generator rejection.
