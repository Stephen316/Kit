# A resident decoder outlives its waiting worker

Moving SDK work into a supervisor-owned resident process changes the lifetime and memory ownership boundary.
Stopping the ordinary waiting worker does not stop that separate reader process.
The worker's memory receipt also measures its proxy process group, not resident SDK work.

Bind each resident request to the actual live worker identity, controller claim, generation, attempt and fingerprint.
Reject abandoned queued claims, watch active claims and pool pauses, stop the owned reader on active cancellation, and gate staged result publication on current claim and deadline checks.
The normal catalogue pause deliberately drains active claims; the explicit supervisor pool pause aborts them.
A later live claim replaces a reader stopped by claim cancellation within the same mailbox owner. Fatal reader failures retain their refusal behavior. See [claim cancellation recovery](ClaimCancellationPoisonsQueue.md).

Measure the reader from process creation through shutdown and retain its separate peak.
Reserve the resident cap in the private supervisor configuration in addition to the effective user reserve, including explicit command-line overrides.
The unchanged per-worker adaptive history describes proxies, so the extra shared reservation is deliberately conservative.
Reject out-of-range totals and preserve the user's saved configuration.

Real Windows process probes exercised active pause, an abandoned queued worker, healthy later work, a new resumed reader, startup budget refusal, ordinary shutdown, reserve overrides and overflow refusal.
The complete suite includes these process probes under `tests/CliResearch/ReaderSession/`.
See the [delivery entry](../../../../Changes/Research/Readers/Sessions/SolidworksCatalogueResident.md) for revision-bound campaign evidence and limitations.
