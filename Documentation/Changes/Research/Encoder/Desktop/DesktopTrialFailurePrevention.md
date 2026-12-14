# Prevent repeat failures in SOLIDWORKS desktop research

A fresh-process catalogue batch runs an independent canary for each repeated builder cohort that lacks qualified evidence in the batch.
A cohort has one recipe, capture mode and operation kind.
The canary completes both native phases and the existing evidence checks before its siblings can start.
A failed canary leaves the other cohorts eligible.
The report identifies siblings held by the circuit as unattempted and records the exact failed case and evidence fingerprint.

Only recognized infrastructure failures can retry a native phase after confirmed owned cleanup.
The phase lifetime retains the primary case failure when the native worker provides it.
Process cleanup failures have separate fields.
The [native program cleanup repair](https://github.com/TryUniCAD/Kit/pull/520) tracks authoring paths that previously masked the primary exception.
An unconfirmed owned exit blocks launches and requires operator recovery.
An immutable capture contract failure stops automatic replay.
Keep the native attempt folders with the checkpoint directory when resuming.

The desktop trial command can start its closing control after all eligible editors and independent fresh verifiers confirm exit.
Offline comparisons can continue during that control.
The final report still verifies control order, build, source, process identity and measurement.
Both writer receipts remain gated by the final controls and semantic comparisons.

With `--source-cache on`, one campaign owns separate writer and receipt replay process pools.
A replay independently regenerates and checks the written candidates.
A worker crash, deadline, malformed response or changed checkout or source invalidates the affected campaign work.
The batch report records the writer and replay process counts and work timings.
With source caching off, the existing independent writer process path remains available.

## Expected trade-off and evidence

An isolated canary can add a native start to the first healthy batch for a repeated cohort.
Successful groups retain their existing hash-bound recovery checkpoints.
These changes do not qualify a new feature or establish conversion acceptance.

One prior four-case mirror campaign ended after 410.916 seconds and three capture attempts with zero verified cases.
The prior 62-case catalogue measured 95.2% of its wall time inside native author sessions.
Those observations motivate failure prevention and remain evidence from earlier revisions.

## Process verification

Thirteen controlled process checks passed for admission, independent verification handoff and supervisor retry routing.
Two restart checks passed for exact failure evidence, healthy sibling salvage and witness tamper refusal.
The offline process check passed for worker reuse, exact regenerated candidates, corruption refusal, malformed replies and worker exit.
These checks used disposable processes without SOLIDWORKS. Matched licensed timing remains pending.

The stacked branch restores the accepted main-branch PR CodeQL workflow and registers its existing checks.
This preserves the current hosted security gate on this integration base.
