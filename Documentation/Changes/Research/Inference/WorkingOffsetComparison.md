# Compare a sealed crossed-offset control

Configure `learning.offset_candidates.path` and `learning.offset_candidates.sha256`
with the frozen held switch result. `reader_revision` can pin the expected
switch reader explicitly. Call
`WorkingOffsetComparison.Attach(learning, offset_challenge, run, save, digest)`
after planning. Later working runs can use `offset_candidates.proposal.path`
and `offset_candidates.proposal.sha256` to replay the original admitted
proposal when the current planner sees its existing owner claim.

`OffsetSwitchComparison.json` can include a `frozen_request` once the existing
guard admits the proposal. This carries the exact proposal, candidate set,
capture configuration, and reader pins. The capture owner must preserve it
in the existing `ProgressCapture` request and admission. A report without
that exact pre-capture freeze holds. The comparator never starts capture or
changes an owner allowance.

The comparison repeats the pinned native receipt verifier. It requires two
fresh-process XY baseline saves with reversed start offset and forward
extrusion, and an independent reverse-extrusion variant that preserves the
reversed start. It checks case and edit tokens, archive and resolved-stream
hashes, checkpoints, claims, reservations, and the frozen discovery and
reserved source rosters. Both the original candidate reader and the working
typed reader run at their pinned revisions. A report records which candidates
survived and any disagreement with `moFromEndSpec_c.f20`.

The fresh result is counterexample discovery evidence. Its consumed tokens
stay in the comparison receipt. Zero, one, or multiple survivors grant no
registry admission, publication or native acceptance. An unchanged sealed
comparison can replay, and conflicting evidence cannot overwrite it.

At `1f259b026817fcf77b170e6d37117eff4252f09f`, the offline process verified the
frozen roster of 58 cases and 696 source, checkpoint, and archive identities.
It rescored 30 real retained saves in three previously reserved cases. All
95 alternatives still agreed. The actual held working proposal emitted no
capture request. The current guard also held a scratch copy marked ready.
The request validator accepted the pinned freeze structure in prepare-only
mode. A scratch unbound claim and native measurements from an ordinary
offset case both refused. The process evidence SHA-256 was
`f27231678b9d0a8341ce31656ee25998cc2e6a2cf06c4675b8db67a18028dd25`.
No SOLIDWORKS process started. A complete sealed native crossed case is
still required to evaluate candidate elimination on that contrast.
