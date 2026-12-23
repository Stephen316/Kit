# Supervise offline gap progress

Add `gap_progress` to a trusted supervisor configuration to enable the
one-shot offline adapter. Its value is an object containing `config`, an
absolute path to the adapter configuration, and `sha256`, the lowercase
SHA-256 of that file. The adapter stop marker must be the guard's `Stop.json`.
Only reviewed offline workers belong in the adapter configuration.
Omit the option to retain the previous supervisor behavior.

The supervisor records the child identity before release, observes its exit,
report hash and wait condition, and reconciles an interrupted wake. It waits
without repeated launches when inputs and the report do not change. A changed
selection, ranking, controller ledger or report can trigger another wake.
The enabled supervisor remains present while waiting until the guard stops it.
This is research progress, not native capture authorization or CAD acceptance.

The production supervisor may have a newer staged Windows copy that is not in
Git. Reconcile this small patch with that copy before deployment; do not replace
it blindly. Windows child launch and shutdown and a live capture guard require
separate native verification.

## Linux process verification

At revision `9a20a5b3cab189b13dd46afb963be5b7a80451ed`, the process check
used the recorded ranking and selection as inputs and synthetic offline work.
It completed two items, held a drained wait without repeated wakes, reacted to a
changed ranking and selection, recovered an interrupted child without repeating
its item, tracked a live child across supervisor restart, stopped an active
child and worker, and refused a changed config hash.
An unrelated worker remained running during a failed gap child and pin refusal.
The absent option produced the baseline supervisor status apart from PID and time.

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapSupervision.py --ranking /tmp/c2/First/Ranking.json --selection /tmp/c2/First/Selection.json --output /tmp/gap-supervision-check-04 --base-revision 91fb1e13de0e37915e9b3354c5d7af74835f73e1
```

This synthetic guard does not establish a live guard transition. The check
uses Linux process signals and does not execute Windows process creation,
Job Object cleanup, or the actual 20-second polling interval.
