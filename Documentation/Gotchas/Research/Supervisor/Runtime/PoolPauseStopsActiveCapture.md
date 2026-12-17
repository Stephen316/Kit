# Pool pause stops active capture sessions

The existing supervisor pool pause is a stop request for sessions already running in
that pool. It is not an admission-only barrier. Using it to switch variants could stop
a live native case. `Sessions.py` calls `begin_stop("pool_paused", ...)` during tending.

Use the cooperative `CaptureAdmission.json` handshake instead: only native claiming
is held while existing sessions and decoder pools continue. A source pin without
that handshake cannot acquire the behavior from a guard-only update. Preserve its
immutable checkout and wait for a natural drain before deployment.
See the [gate change](../../../../Changes/Research/Operations/CaptureVariantAcceptanceGate.md).
