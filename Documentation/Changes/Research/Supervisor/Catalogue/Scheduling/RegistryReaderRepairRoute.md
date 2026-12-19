# Registry reader repair route

Tickets classified as `reader structure` start from the reader revision in
`RegistryQualification.json`. The dispatcher uses a detached repair worktree
and leaves the configured pin untouched. The other classes continue through
owner compilation and checker replay.

The reader gate permits Python changes under
`src/convert/adapters/solidworks/` within the reader scope. It imports the
candidate SDK in a fresh process and replays the owner's `Learn` or
`Structure` stage on its frozen capture set. Every ticket recipe must gain a
verified field or reach a passing state. All replayable recipes must retain
their verification progress. Recipes without all required captures are
recorded as unavailable.

The gate also compares parsed parameters by native file, including their
ownership, roles, values, units and expressions. Each measured difference
requires an explanation keyed by its generated change ID. The ticket's
attempt evidence records the before and after results, native file digests,
parameter changes and explanations.

The integrator fast-forwards `codex/sketch-radius-scalars` only from the
verified reader base. It creates a fresh detached pin in `D:/KitRuns/ReaderPins`
and publishes its `reader_sha` and `reader` path to `Repairs/Ready.json`.
AutoDeploy passes the path to HandoffRegistry even when the owner revision
is already current. The dispatcher admits one reader repair at a time for the
current pin and waits for the next pin before dispatching more reader repairs. The owner retires the covered recipes once after the
new reader revision is pinned.

Both repair commands accept `--registry-config` for isolated operation.
For a smoke run, also use `--worktrees`, `--agent-command`, and the integrator's
`--remote` and `--reader-pins` with temporary paths. Reader-route verification
is offline, and native capture acceptance remains with the registry owner.

## Verification

A Windows smoke run used a fake agent, temporary owner and reader
repositories, and a local bare remote. The gate rejected an out-of-scope edit,
a regression in the structure control, and unexplained parameter differences.
It accepted the fourth attempt after all four parameter deltas were explained
across the ten native fixtures. The ticket's learning stage went from partial
to qualified, two other recipes preserved their status, and one incomplete
recipe was recorded as unavailable.

The bare remote fast-forwarded only the reader branch. The baseline pin
remained clean, the reader-only handoff command passed the new path as its
fourth argument, and the copied ledger retired the ticket recipe exactly
once after switching pins. A second ticket waited for an updated pin, and a divergent local reader branch was preserved.

Separately, two replays of 20 copied native files using reader revision
`f9b8e21a216719b063d062441063c65b7a3b4ff4` produced identical parameter
dumps and learning results. Neither run launched SOLIDWORKS.
