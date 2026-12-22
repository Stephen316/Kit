# Durable offline gap progress

`GapProgress.py` turns a matched `Selection.json` and `Ranking.json` into a
one-shot controller wake. It records every decision and uses the existing
controller ledger for eligible offline claims, one bounded attempt per
identity, receipts and settlement. The identity includes the gap, decision, recipe,
experiment, reader revision, ranking rule and sorted source hashes. When one of
these changes the work is new; older results and queued jobs do not count or run
in its place. Other changes to the ranking keep finished work. A failed or interrupted item is held independently rather than
retried automatically. No capture is authorized by the selection.

## Configuration and use

Create a trusted JSON configuration with absolute paths. `store` may be a new
local controller store. The stop marker should be the supervisor guard's
existing `Stop.json`. Configure only reviewed offline worker commands; the
selection supplies data, never command text. No worker is provided by this
adapter. Executable capture decisions always wait for the native owner.

```json
{
  "selection": "/research/First/Selection.json",
  "ranking": "/research/First/Ranking.json",
  "store": "/research/GapStore",
  "stop_marker": "/research/Guard/Stop.json",
  "timeout_seconds": 300,
  "workers": {
    "investigate_reader": ["/trusted/python", "-B", "/trusted/offline-worker.py"]
  }
}
```

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/GapProgress.py --config /research/GapProgressConfig.json wake
python -B re/automation/InferenceGrid/Authoring/Independent/GapProgress.py --config /research/GapProgressConfig.json status
```

Each wake runs at most one configured command without a shell. The worker
receives `GAP_JOB`, `GAP_INDEX`, `GAP_SELECTION`, `GAP_RANKING` and
`GAP_RESULT` in its environment. `GAP_INDEX` selects the matching decision
and ranked gap. The selection and ranking paths name pinned controller objects,
not mutable source files. The worker must exit zero and write the following JSON to
`GAP_RESULT`:

```json
{
  "job": "the exact GAP_JOB value",
  "outcome": "completed",
  "reason": "what the worker actually verified",
  "evidence": [{"path": "/absolute/evidence/path", "sha256": "the file SHA-256"}]
}
```

`waiting_evidence` and `rejected` are also accepted outcomes. Completion
requires at least one existing evidence file with a matching digest; it does
not certify the evidence's scientific meaning. Status rechecks its bytes,
separates discovery results from accepted capabilities, and records no native
acceptance. Missing workers, native-owner decisions, held attempts and changed
evidence have explicit reasons. A drained queue reports its wait and resume
trigger rather than claiming the research complete. A stop marker prevents new
admission and requests termination of an active worker.

A gated process launch records the worker PID and creation time before the
command can run. On restart the adapter fences an identified orphan and holds
an interrupted attempt, or settles a saved result; it republishes a settled
receipt without repeating the attempt. If a process group remains but its
leader identity cannot be established, recovery refuses to signal it and
requires inspection. Workers must not detach from the recorded process group
or Windows job. The controller's receipt remains authoritative; a result
file by itself is not success. Give the store and worker configuration a
private, trusted owner and retain them across wakes. Worker commands may have
side effects: inspect a held attempt before changing inputs or starting a new
identity. This adapter does not perform model calls or native captures.

## Supervisor integration

[The optional supervisor child](GapSupervisor.md) implements the hook below.
[The retained control worker](RetainedGapWorker.md) is the first reviewed worker.

`SuperviseResearch.py` is intentionally unchanged. After its existing guard
and stop checks, have it start this exact one-shot command as a tracked child
when no prior gap child is live:

```python
subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name("Independent") / "GapProgress.py"),
                  "--config", str(gap_config), "wake"], cwd=ROOT)
```

Observe the child's exit and `GapProgress.json` in the existing worker status;
do not block the supervisor loop or start a daemon. Re-wake for a ready item,
an interrupted child needing reconciliation, or after the reported trigger
changes (including the selection, ranking, worker configuration or stop
marker). Treat a waiting/drained report as waiting, not continuous activity.
The supervisor must pin and trust `gap_config` through its existing settings
and coordinate child shutdown; the command above alone does not supply that
integration or an offline worker.

## Verification

The process check accepts the real ranking and selection read-only, makes
bounded copies and uses synthetic offline workers:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapProgress.py --ranking /tmp/c2/First/Ranking.json --selection /tmp/c2/First/Selection.json --output /tmp/gap-check
```

On Linux it exercised success, a local failure, concurrent wakes, a live
orphan, `SIGKILL` at claim/result/settlement boundaries, changed evidence,
reader-revision invalidation, the stop marker and a drained wait. The full
205-decision input was also imported with no configured workers. Windows
process creation and termination paths use the existing controller helpers
but were not executed here. These checks do not establish native CAD
acceptance.
