# Frozen hole support plan discovery

`HoleSupportResume.Discover(profile, store_path, sources, revision, baseline,
snapshot, build)` looks for an existing qualification owner ledger and its
frozen prepared plan before any new controls are selected. If neither exists it
returns `absent`. If an allowance exists, it validates the original plan,
case digests, fixed budget, source revision, build, snapshot, guard, host,
owner claims and current exposure under the shared owner lock, and returns the
same plan as a `prepared` challenge. Changed or incomplete reservations hold;
they must not fall through to fresh selection. A zero-budget owner with an
existing reservation holds without mutation; with no reservation it returns
`absent` so offline planning can continue.

The caller should use the returned challenge on `resumed`, select a fresh plan
only on `absent`, and retain a hold on any other result. Discovery makes no
native call, changes no budget and grants no capture authority. A charged role
is not repeated; the existing supervised cycle decides whether an already
completed report can be reconciled or owner recovery is required.

Offline verification uses an isolated synthetic guard and SQLite owner boundary
to check an unchanged reservation, a charged claim, scope conflicts and the
incomplete-plan hold. No native capture was started.
