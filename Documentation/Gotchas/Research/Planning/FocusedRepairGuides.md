# Small edits can require large complete review snapshots

A six-line recovery note changed the shared research CLI guide on PR #381.
The reviewer supplies the complete before, after and live-target guide, not just those six lines.
That guide used approximately 150,000 encoded context bytes; the changed shared PR inventory used another 167,000 bytes.
The trusted collector therefore omitted generated views even after the board data rebuilt exactly.

Keep bounded recovery guidance in its focused task guide and link it from the behavior entry.
Keep the trusted-base historical PR inventory byte-identical and retain its date.
Refresh the active repair in an explicitly linked [scoped forge observation](../../../Planning/CaptureRepairObservation.json), with the superseded full inventory pinned by its exact revision.
This does not declare the historical global inventory fresh or infer other PRs' readiness.
Regenerate planning views and verify actual context coverage before requesting reassessment.
Never remove required ownership, dependency, failure or acceptance records to fit a review budget.
