# Portable rule gate history and evidence levels

The gate now serializes concurrent attempts with SQLite instead of POSIX file
locks, and commits its history with full-synchronous SQLite transactions. It
uses a separate lock database so interrupted evaluations can still publish a
held state and retire their validation lineage durably. The shared record and
verdict validator includes an explicit evidence level and the store requires an
explicit opt-in to disclosed-disjoint research reads. See the
[gate contract](RulePromotionGate.md) for the interface and real-chain results.

Linux process checks exercised held and contradictory inputs, explicit evidence
levels, publication races and a SIGKILL before gate publication. The knowledge
process check exercised disclosed-read opt-in, write refusal, dependency
invalidation, concurrent additions and rollback after SIGKILL. The recorded midplane field result is disclosed-disjoint only; extrusion is held.
Neither result establishes native CAD acceptance. Windows
locking, concurrent processes, power-loss durability and recovery remain
unverified. Legacy JSON histories are refused pending an offline migration.

Before using this on Windows, run both process checks with the Windows Python
and explicit reader and read-output paths; then run the real chains, two
concurrent gate processes, forced termination after gate/apply/lookup and
inside transactions, retry and tampered-evidence refusal on the actual target
filesystem. Verify SQLite locking and durability on that filesystem. Existing
`RuleGate.json` histories remain blocked until a crash-safe offline migration
preserves their complete retired-lineage history.
