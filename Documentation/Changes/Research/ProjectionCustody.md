# Controller custody for projection scoring

Use the [reserved scorer](ProjectionScoring.md) after the owner has
completed one [private batch](ProjectionStaging.md). No new switch is
needed. The owner file now contains exactly two JSON objects.

- `admission` contains the unchanged object used for staging. The recorded
  capture root, private run, host digest, revision and reservation must
  agree. Keep the native session directory and the complete controller
  store in place.
- `completion` contains the entire controller job status row, including its state.
  Keep the original row for [interruption recovery](ProjectionAttemptFiles.md)
  after the [single launch](ProjectionLaunch.md). For a completed job retain
  `id`, `generation`, `fingerprint`, `result` and `receipt` from the owner.
  Pass the independently trusted file digest as `--owner-sha256` and
  preserve those bytes for restart. Self-generated pins cannot establish
  who authorized a run or when it was launched.

Scoring reconstructs the scheduled job from the frozen designs and the
immutable controller input. It checks the reservation's job digest, the
single completed attempt, execution fingerprint, source roster and process
exit. It reads the accepted report and bundle artifacts by hash. Each
case needs a successful fresh measurement, its own scheduled input and
the two matching archives. The native batch manifest must list exactly
the expected configuration paths in order. Only the batch wrapper is
removed before comparing the report with a fresh VerifySolid replay.
Scoring rechecks the completed job before writing results. A failed
verification produces no new score. An earlier hand-written case roster
cannot replace the controller receipts.

Offline process checks used a temporary pinned fixture and an isolated
controller with four synthetic cases and eight exposed training saves.
Two runs reproduced identical scores. A stale generation, another baseline,
an extra owner field, changed bundle bytes and reordered manifest were
refused. The successful exercise substituted retained measurements at
the verifier boundary. The actual verifier rejected the synthetic case
directories. A second controller replay checked the session and receipt
chain on the four reversed training cases. Neither exercise establishes
independent validation, native capture eligibility or conversion success.
