# Read gap-selection exposure history

`RankGaps.py` can exclude previously exposed cases using the existing exposure
store, frozen baseline, owner snapshot, capture claims, archive roots and prior
selections. Pass **all** roots and prior selections, including retired and failed
work; an omitted history cannot be inferred from a digest. The command inventories
cases recursively, including partial captures, retries and rejected work.
An archive belongs to a case only beside its case file, inside that case's own
recipe folder, or in the `Native` folder of its claim.
Unattributed native archives, unreadable or changing inputs, a stale snapshot,
an active writer or an incomplete roster hold executable decisions as
`exposure_held` with the reason. Offline decisions continue. A fresh executable
case remains a proposal, not capture authorization.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/RankGaps.py \
  --run RUN --output NEW_DIRECTORY --exposure-store STORE \
  --exposure-baseline FROZEN_SHA256 --exposure-snapshot STATUS_JSON \
  --exposure-snapshot-sha256 STATUS_SHA256 --claim-root CLAIM_ROOT \
  --archive-root ARCHIVE_ROOT --reserved PRIOR_SELECTION_JSON
```

Repeat `--claim-root`, `--archive-root` and `--reserved` for their complete
rosters. Omit `--reserved` only when there are no earlier selections. Supplying
any exposure option requests the full check. With no exposure options, every
executable case is held. `--exposure-unchecked` proposes cases anyway, for an
offline preview only, and records `exposure: {status: "not_checked", ...}` in
`Selection.json`; these proposals still require the owner's exposure check. The older `--baseline` still compares rankings;
`--exposure-baseline` is the distinct frozen exposure identity. The public
`Gather` helper returns `complete` or `held`; `RequireComplete` raises on hold.

## Locking and limitations

The exposure database and WAL are never opened for writing. A read-only SQLite
connection uses timeout zero, begins a transaction, performs real reads and
compares `data_version` after ending the transaction. The main file and WAL are
hashed before and after, and rollback journals are held. A clean closed WAL
store is opened immutable only when both sidecars are absent, to avoid creating
them. An existing WAL may use its shared-memory index; SQLite can change this
transient `-shm` state while reading. A read-only SQLite transaction alone cannot
prove no writer: rollback RESERVED locks coexist with readers, and WAL readers
and writers coexist. `data_version` detects commits by other connections, not
uncommitted work or changes after the final check.

The separate-process lock probe checks the SQLite rollback RESERVED byte and
WAL write-lock byte: Linux 64-bit uses `F_GETLK`; Windows uses a nonblocking
`msvcrt.locking` exclusive byte lock on a read-only handle and immediately
unlocks it. Failure to open, lock or unlock holds; this can briefly delay a
writer but does not write database contents. Other platforms hold. This checks
SQLite's standard local VFS; custom VFSes and filesystems with unreliable locks
are not supported. SQLite's [rollback locking](https://sqlite.org/lockingv3.html),
[WAL format](https://sqlite.org/walformat.html#wal_locks),
[WAL concurrency](https://sqlite.org/wal.html), and
[`data_version`](https://sqlite.org/pragma.html#pragma_data_version) describe
these distinct states. Microsoft's [`_locking` documentation](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/locking?view=msvc-170)
shows locking on a read-only descriptor and permits ranges beyond EOF.

This is not a reservation. POSIX `F_GETLK` does not report locks held by the
same process, and closing another descriptor can release process-owned POSIX
locks, so run the selector in a separate process from all writers. A writer can
start and finish between probes, after the final check, or before capture; an
uncommitted same-process writer may also be missed. A brief change restored
between directory scans or a same-size rewrite on a coarse-timestamp filesystem
can escape metadata comparisons; parsed case and selection bytes are hashed on
both scans, but scans are not an atomic filesystem snapshot. The owner must
re-inventory the complete trusted roots and atomically check/reserve the selected
case tokens against concurrent disclosures immediately before admission, and
hold if that cannot be done. `RankGaps.py` does not perform this admission;
existing capture admission by itself is not proof of a global exposure check.
Without that separate owner check these race windows are **not covered**.

Paths are absolute and resolved; symlinks and junctions are held. Windows path
comparison is case-insensitive and handles drive letters, but case-sensitive
Windows directories, hard-link aliases, remote filesystems and untrusted path
replacement are not supported. Sharing or access failures hold rather than
assuming an absent file. Hashes protect parsed inputs against coarse mtime
resolution, not changes before or after the observed inventory. Frozen training
worker inventories must still match; later validation reservations are included.

## Verification

On Linux, Python 3.14 exercised real SQLite processes and a filtered three-part
finished run, with no reserved V8, P05 or revolve inputs:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapExposure.py --ranking /tmp/final/Ranking.json --selection /tmp/final/Selection.json --run /tmp/gap-exposure-safe-small
```

It passed consumed-probe and holdout exclusion, retry and retired history,
missing and corrupted data, an untracked training worker, rollback RESERVED and
uncommitted WAL writers, concurrent WAL commit, a same-size history rewrite with
restored mtime, and CLI complete/held/offline paths. The retained archive fixture is synthetic. No Windows process was run.
On Windows, provide a finished safe run and a corresponding real ranking and
selection with at least five selected cases; none may contain reserved V8, P05
or revolve inputs. From the checkout, run this one command with actual paths:

```powershell
py -3.14 -B re/automation/InferenceGrid/Authoring/Independent/CheckGapExposure.py --ranking C:\Research\SafeSelection\Ranking.json --selection C:\Research\SafeSelection\Selection.json --run C:\Research\SafeRun
```

Require `status: passed` and `cli_integration: true`. This must exercise Windows
read-only lock compatibility for idle and closed WAL stores, rollback RESERVED,
WAL writers with and without uncommitted writes, concurrent commit, path case and
drive spelling, direct and nested junction refusal, an exclusive Windows sharing
conflict, the restored-mtime rewrite, and unchanged database bytes. A symlink test is skipped if Windows denies symlink creation. The current
fixture does not induce every possible native sharing error or short-lived
metadata race; separately verify those against the production filesystem and
owner admission before relying on it. No SOLIDWORKS, model call or native CAD
acceptance was performed.
