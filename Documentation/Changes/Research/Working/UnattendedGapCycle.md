# Unattended gap cycle

One supervised configuration now runs the offline research cycle without a
manual step: read the parts in a folder, rank their gaps, compare retained
controls, evaluate a frozen rule, replay that rule on the original part and
wait for the next part or an owner. `SuperviseResearch.py` stays the only
scheduler and `GapProgress.py` the only queue.

## Configuration

Use `intake` instead of `selection` and `ranking` in the gap configuration.
All paths are absolute.

```json
{
  "intake": {
    "folder": "/research/Parts",
    "state": "/research/Intake",
    "revision": "<commit of this checkout>",
    "reader": {"root": "/research/Reader", "revision": "<reader commit>"},
    "rank_arguments": []
  },
  "store": "/research/GapStore",
  "stop_marker": "/research/Guard/Stop.json",
  "timeout_seconds": 1800,
  "workers": {"retained_controls": ["/trusted/python", "-B", ".../RetainedWorker.py", "..."]},
  "rule_workers": {"extrude-midplane": ["/trusted/python", "-B", ".../RuleWorker.py", "..."]}
}
```

- `rank_arguments` passes exposure history to `RankGaps.py`. Without it every
  capture is held. `--exposure-unchecked` is refused here.
- `rule_workers` maps a recipe or `stage:missing_extrusion_direction` to a command.
  A stage-keyed job requires usable, non-reserved sources. A gap whose capture still waits for
  its owner gets a second job, `offline_rule`, with its own identity. The capture
  decision is left as it was and is never admitted by this path.
- `RuleWorker.py --replay-argv FILE` names a JSON argument list for the replay
  command, for example `RunRuleReplay.py --evidence-level disclosed_disjoint`.
  Without it a validated rule stays `waiting_evidence`.

Adding, changing or removing a part wakes the supervisor. Finished reads are
reused. A job is identified by its gap, sources, reader, ranking rule,
experiment and worker, so a new part repeats only the experiments whose gap it
shares. This changes job identities once: work in an existing store runs again.

The intake holds results to the exact bytes they came from:

- Reading, ranking and workers use content-named copies under the intake state,
  so an edit during a wake cannot mix two versions. Copies of removed parts are
  deleted and the 20 newest rankings are kept. Finished reads are not pruned.
- Each recheck compares content, so an edit that keeps its size and time is found.
- Files and folders named in `rank_arguments` are part of the batch identity. Inside
  a folder, files over 4 MiB are compared by size and times only.
- The files named in a worker command are part of the job identity, with the rule
  scripts and frozen records in this research folder that they reach. A repaired rule
  or a new version of it is therefore new work. Folders in that command, shared
  tools outside the research folder and data files outside this checkout that a replay
  command names are not part of it. The rule store accepts one
  record for each rule id, so changed rule code also needs a new id or a new store;
  until then the rule is held with that reason.
- A finished result whose evidence changed is repeated, at most three times, and then
  held with that reason. A rule attempt counts as completed only when its replay closed
  the gap it was selected for; up to five usable originals are tried.
- Jobs of earlier rankings that never ran are forgotten. Finished ones are forgotten
  oldest first above 8000, because the ledger refuses more than 10000. Their attempt
  folders stay on disk.
- `status` adds `intake_changed_since_batch` when the folder no longer matches the
  batch it reports.
- A part that cannot be read or is still being written is held by name in
  `Current.json` while other parts continue.
- `timeout_seconds` in `intake` limits each step, 3600 by default. A step that
  fails is tried twice for the same input, then waits with its reason.
- Removing the last part, or a failed intake, leaves no earlier result current.

`CheckGapIntake.py` checks each of these with the real reader and ranking. Its
worker is a stand-in that only records its selection.

`CheckUnattended.py` runs the real supervisor on real retained parts. It only
shortens the supervisor's polling interval.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/CheckUnattended.py \
  --reader-root READER --reader-revision COMMIT --replay-argv REPLAY_JSON --output NEW_DIRECTORY
```

On Linux it passed: first experiment completed; the frozen midplane rule ran, closed
nothing and was held although its supervisor was killed; the next task's killed worker was held; capture stayed
with its owner; a part added later was processed and unaffected work was kept; a
drained queue read as no eligible work; changed evidence led to one new attempt;
another reader revision withdrew results; the stop marker ended the run.

## Limits

- No capture runs here. Midplane validation is disclosed, not blind.
- P03, P04, midplane and the held [direction rule](PrincipalPlaneBossDirection.md) have
  offline workers. The midplane rule agrees with the reader and closes no gap, so no
  approved rule closes one yet. Other gaps wait and say why.
- A worker stopped by a crash or restart is held once for inspection, not repeated.
- Finished reads and attempt folders are never deleted. A long run needs disk space.
- On Linux a process is recognised by its number and start tick, which a reboot can
  repeat. Windows uses the absolute creation time.
- On Windows this check passed ten of ten at `5a85b9a721`, and a scheduled task
  restarted a killed supervisor. Starting again after a computer restart is
  untested. See [the Windows result](GapSupervisorEvidenceAndWindows.md).
- While one intake step is held, no other gap work runs.
