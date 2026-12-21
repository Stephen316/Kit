# Training growth after projection reservation

An append-only archive ledger preserves whole-file exclusions. The resolved
stream exclusions come from the reports available at reservation time.
A new training archive could therefore share a stream with a differently
packaged validation file without sharing its archive digest.

Keep the sealed history stable through scoring. If it advances, the
[checkpoint check](../../Changes/Research/ProjectionCheckpoint.md) holds
that cohort even after catalogue republication. Never roll back the ledger
or relabel disclosed cases as independent.
