# Reserve and publish private projection comparisons

Use the [reserved scoring command](ProjectionScoring.md) with an unused
private output path on a filesystem that supports hard links. Keep the
shared exposure store and training catalogue intact. Updated reservations
pin the staging and custody checks, exposure handlers, controller records,
bundle reader and execution contracts alongside the comparison rules.
Recreate the freeze for unused designs when the pins change. Never reuse
disclosed cases to validate another rule.

The scorer claims the owner and every archive and resolved-stream token
in one SQLite transaction before replay. After replay it stages complete
JSON beside the destination. It holds the shared store write lock while
rechecking overlap, ownership, rule pins, training checkpoint and job
completion and linking the file at the unused path. Another writer can
receive a busy error. Resume with identical pins after settling contention.
The lock covers this exposure database only. Keep the scalar registry and
controller settled throughout. A crash can leave private staging files.
Treat only a complete owner-verified result at the requested path as a
snapshot. Publication does not grant production or native acceptance.

After reproducing the [prior owner gap](../../Gotchas/Research/ProjectionOwnerGap.md),
the test at `f9e7e0728d` rolled back the simulated interruption, reopened cleanly,
refused a different owner, blocked a competing process during publication,
preserved an existing report and refused a later conflicting token.
A simulated controller completion with exposed training inputs and a
fixture native verifier rejected changed generation, receipt and result
pins. Repeated streams and catalogue growth were also refused.
No independent cohort was scored.
