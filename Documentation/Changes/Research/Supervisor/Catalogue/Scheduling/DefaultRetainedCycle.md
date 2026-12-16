# Default retained evidence cycle

The Windows research launcher hands an exhausted capture queue to offline
SOLIDWORKS replay. It uses the [existing capture selection](RetainedFirst.md)
and never starts a new capture, clears a hold or marks a feature done.

## Installation

Use trusted clean research, SDK and verifier worktrees. The SDK may be an
isolated integration revision. The verifier must support strict inventory
comparison from PR #632. Create an empty local output directory. In the
guard directory put a RetainedCycle.json object with absolute paths in
`reader`, `verifier` and `output` and a `pins` object containing the full
Git commits for `runner`, `reader` and `verifier`. Keep that configuration
and the output under trusted owner control.

From re/automation/InferenceGrid/Authoring use the locked research Python.

~~~text
python -B PrepareCycleLauncher.py ORIGINAL_LAUNCHER CANDIDATE --runner RUNNER_ROOT
python -B RetainedCycle.py GUARD/RetainedCycle.json --limit 2
~~~

The generator accepts only the known RunGuardRestored.py launcher and
creates a new file. During a drained handover preserve the original launcher
and status, check the candidate and atomically replace only the launcher.
Keep GuardCombined.py, native supervision and Stop.json intact. Restore the
saved launcher for rollback. The running offline worker observes a stop or
changed guard status between cases. No background timer is installed.

## Operation

A normal guard invocation runs capture first. The exact exhausted state with
zero pending batches starts replay. A prior [failed exhaustion](../../../../../Gotchas/Research/Supervisor/CaptureGuard/ExhaustedGuardStatus.md)
can resume offline without attempting native restoration. An exclusive
SQLite transaction prevents concurrent workers in the same output directory.

Each round takes one case per available feature. The cycle checks controller
receipts and source bytes, then decodes each archive twice. For P02 and P03
it checks unique retained checkpoints against the independent reopened
measurements and requires stored inventory order. Other recipes remain
outside measurement scope. Progress.json reports the current invocation.
Matched cases count only measured fields and inventory. Findings, missing
checkpoints and rejected evidence stay distinct. Inspect the case receipts
and linked report hashes before changing a pin. Unchanged receipts including
holds are skipped. The cycle exits after one pass and does not qualify CAD.

## Verification

A two-case Run37-history smoke replay read eight files. The unbounded
restart skipped both receipts, then confirmed a boss extrusion using the
independent verifier. The live snapshot contained 2,381 eligible cases and
six held capture batches. A staged stop prevented starting work and a
concurrent launcher was refused by the owner lock. Native capture and
conversion acceptance were not exercised by these checks.

Use the optional [operation field reader](OperationFieldCycle.md) to
evaluate scoped bindings against independent measurements alongside replay.
