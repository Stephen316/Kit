# Supervised SOLIDWORKS research after catalogue exhaustion

The [operation field cycle](OperationFieldCycle.md) can hand its exhausted
snapshot to SuperviseResearch.py. Research receipts stay outside the SDK.
The supervisor adopts workers holding their SQLite owner locks. It starts
missing work once per snapshot, revision and receipt count, holds a failed
restart without progress and exits when all workers settle. It writes
Supervisor.json and a local Dashboard.html. Counts overlap across workers.

## Configuration and launch

Use clean, detached copies of the dependencies. Keep the existing guard,
RetainedCycle.json and FieldCycle.json. In the guard directory add two
settings files with absolute paths for output, reader, host and capture_root,
exact capture_revision and host_sha256, and pins.reader and pins.runner
for the SDK and corresponding research checkout. Autonomous.json selects
AdvanceChallenges.py. AutonomousFields.json selects LearningPass.py.

For optional advice, set advice to an object with provider `codex`, auth
`login`, model `gpt-6.1-sol` and max_calls 2 in AutonomousFields.json.
Omit it to disable advice. Only a withdrawn, independently contradicted
scalar with no supported native follow-up may request a proposed control.
The request contains a catalogue recipe, reason and counts. ResearchAdvice.sqlite3
reserves each evidence digest before dispatch. Suggestions cannot run code,
release a hold or approve a rule.

ResearchSupervisor.json contains revision (supervisor commit), snapshot
(SHA-256 of Status.json), output (existing absolute directory) and workers.
Each worker supplies root, revision, config (basename), config_sha256,
script (basename), progress, lock, receipts and snapshot. Use absolute
paths for worker data. Under re/automation/InferenceGrid/Authoring run
`python -B SuperviseResearch.py GUARD/ResearchSupervisor.json` with the
configured Windows research interpreter. The deployed workers are

| Worker | Script | Report | Lock |
| --- | --- | --- | --- |
| replay | RetainedCycle.py | Progress.json | Owner.sqlite3 |
| operations | FieldCycle.py | Progress.json | Owner.sqlite3 |
| repair | RepairFields.py | Radius-REV/Result.json | Radius-REV/Owner.sqlite3 |
| draft | RepairFields.py | Draft-REV/Result.json | Draft-REV/Owner.sqlite3 |
| native | AdvanceChallenges.py | Challenges/Progress.json | Challenges/Owner.sqlite3 |
| learning | LearningPass.py | Learning.json | Learning.sqlite3 |

Repairs use FieldCycle.json and their own revision under the field epoch.
Set receipts to the per-worker receipt directory, including the epoch
for operations and learning. The default launcher upgrade is specific to
the recognized field and radius installation. Run
`python -B PrepareResearchSupervisor.py CURRENT UNUSED SUPERVISOR_ROOT`.
Stage the result with a stop marker, verify its hash, then replace the
launcher atomically at a drained owner boundary and keep a rollback copy.
Stop.json prevents new work. A changed snapshot requires fresh pins.
After stopping and draining workers, restore the previous launcher to undo
the handover. No persistent service is installed.

## Evidence and limits

On the December 16 snapshot, runner 8176baf62 admitted one midplane
challenge at 73.1234 degrees. Seven verified saves earned admission for a
71.251 and 71.253 degree two-direction challenge. Eight saves passed with
distinct author and reopen processes. Swapped directions failed. Replaying
the coordinator preserved both claims, reports and outcomes without a save.
This exhausts the implemented discriminators. Six prior repeats remain held.

Runner f075f0925 learned move X and scale from one case apiece and required
five distinct validation cases each. It compared 120 and 148 non-training
files respectively, including those controls. Both rejected changed copies.
Run `python -B LearningPass.py CONFIG RECIPE FILE BUILD` against Enabled.json
in the learned epoch. Separate projections recovered 0.0105343 m and
2.0685 on retained inputs. A mismatch withdraws that projection. Neither
these reads nor the repair reports qualify an entire feature or conversion.

Runner 7b7f51c41 adopted the two live workers, preserved drained challenges
and recovered the draft angle on 176 files across 44 cases.
The original field worker later withdrew offset-start extrusion on an
unseen signature. That read stays held pending independent evidence. A staged stop prevented dispatch and a changed
configuration failed closed. Live advice usage was zero. Unknown feature
semantics, other application builds, unattended changes to production code
and new snapshot approval remain outside this cycle.

[Adaptive controls](AdaptiveControls.md) extends this installation with
measurement-driven length recovery and major-arc controls.
