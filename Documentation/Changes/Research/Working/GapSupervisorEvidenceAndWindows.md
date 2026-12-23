# Gap supervision evidence and Windows launch repairs

The optional gap supervisor rechecks completed evidence at most once per 30
seconds while waiting. It republishes changed status without rerunning the
worker. A missing or byte-changed file loses verified status even when its size
and timestamp are unchanged; restored evidence can become verified again. A
running child is not rechecked concurrently. This remains offline research,
not native CAD acceptance.

New gap attempt and retained-worker output directories use the first 20 hex
digits of the full identity and store the full identity in `identity.json`.
A prefix collision is refused. Existing full-name directories remain readable.
For example, a realistic `D:/KitRuns/SW-AUTO-PIPELINE/Research/GapProgress/RetainedControls/Experiments/QualifiedReaders/Production/retained-evidence`
root with a reader `document.json` path shrinks from 278 to 234 characters.
Longer configured roots may still exceed legacy Windows limits; choose a short
private root or enable long-path support on the host.

The Windows launcher accepts both file objects and integer descriptors, as
well as the existing null-output and shared-output cases. Gap status writes
retry Windows sharing or lock violations for at most 2.25 seconds, then fail
with the destination named. Other permission errors fail immediately. Retained
selection rejects feature errors, feature warnings, and save warnings.

## Verification

On Linux, the gap progress and supervision process checks exercised interrupted
workers, restart, stop, stable waiting, and changed, removed, and restored
evidence, including same-size and same-timestamp replacement. The Windows
argument check calls the real launcher and process setup with a stubbed kernel;
it does not establish real Windows behavior:

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapProgress.py --windows-argument-check
```

On Windows 10 or later, with Python 3.14, pywin32, Git, the baseline commit
available, and the matched input files placed at the paths below, run this
from a clean checkout. The output directory must not exist. The command prints
`PASS` or `FAIL` and exercises actual launch, kill, orphan recovery and restart:

```powershell
py -3.14 -B re/automation/InferenceGrid/Authoring/Independent/CheckGapSupervision.py --ranking D:/KitRuns/GapInput/Ranking.json --selection D:/KitRuns/GapInput/Selection.json --output D:/KitRuns/GapWindowsCheck --base-revision 6bbb4c4997c35575ae03601f9923f3900d7f9065
```

### Windows result, 23 December 2026

`CheckGapSupervision.py` passed all ten sections on Windows 11 with Python 3.14
at `1de37075b1`, once on a hard disk and once on an NVMe drive. The input was the
synthetic five-decision selection described in the
[pipeline brief](GapPipelineStatus.md). `CheckGapProgress.py` and
`CheckGapIntake.py` passed at the earlier merge `3f62465876`.

The first runs failed and led to these repairs:

- A gap child now holds its own handle to its job object, so killing the
  supervisor no longer kills the running experiment. A replacement supervisor
  follows it by process identity, as on Linux. The handle is given as the child
  resumes, so a child that never started still ends with its starter.
- Stopping after a killed child opened the ledger read-only and failed when an
  unfinished SQLite journal was present. It now opens it for writing.
- A virtual environment's `python.exe` starts a second process, so the check no
  longer compares the launched process number with the supervisor's own.
- Check deadlines allow for slow ledger writes. On a busy hard disk one recovery
  took about 27 seconds. Keep the store, checkout, reader and Python environment
  on a fast drive.

A restart of the whole computer still interrupts the running experiment. That one
item is held for inspection and other work continues. No SOLIDWORKS process or
native acceptance ran.
