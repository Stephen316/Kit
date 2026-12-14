# Wait for shared repair ownership

Two capture-priority programmes can share one repair state and cumulative model allowance.
Previously, the second programme treated another owner's `Repair.lock` as a terminal repair failure after native capture finished.
The broader qualification run hit that condition after all 27 native cases had passed.

The background worker now waits for shared repair ownership without reserving model calls or blocking unrelated native chunks.
It publishes `waiting_for_shared_repair` in the queue status and per-snapshot receipt.
Pause and stop interrupt the wait; resume retains the same snapshots and charged requests.
After the lock becomes available, the existing repair operation revalidates its pinned inputs and enforces the unchanged call allowance.
Errors other than the existing `Busy` lock outcome retain their normal failure handling.

No additional configuration is needed for `--capture-priority --repair-state STATE`.
The lock itself, native ownership, source pins and model limits are unchanged.
Waiting does not grant another model call when the shared allowance is exhausted.

Verification uses separate CLI/native/provider fixture processes and a real operating-system file lock.
The scenarios require native progress while locked, zero model reservations before release, one reservation after release, and pause/resume while the competing owner still holds the lock.
These are process integration checks with no real CAD launch or live AI call.
All ten process scenarios passed at `dd46a94004c33bdb909dc3b4e0a099151c21a108` in 207.17 seconds: three real-lock scenarios and seven existing capture-priority scenarios.
The stale-revision scenario requires no model reservation after a pinned checkout changes while waiting.
Both repair lanes repeat the revision check after acquiring the lock.
See [recorded evidence](../../../../../../re/automation/Acceptance/SharedRepairWait/Evidence.json).
Remote Actions dispatch remains disabled and configured review unavailable; those and merge-group acceptance remain separate gates.
