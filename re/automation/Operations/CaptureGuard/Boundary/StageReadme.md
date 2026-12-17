# Combined core candidate with deployment fixes — unarmed

This bundle is staged only. The builder did not stop, install, arm or launch anything live.
Candidate pin: `{pin}`. It is the reviewed predecessor `{predecessor}` plus the exempt-retry probation correction and the deployment fixes below.
Thin revolution remains disabled. The native regression risk, variant parking and recovery rules of the predecessor bundle are unchanged.

## Bounded routine gate

After the fresh canary, use `BundleOps.py routine --execute` only at a separately reserved native boundary. It prepares and resumes one routine case and retains the published capture and decoder results. Check the receipt with `BundleOps.py check-routine`. Installation requires that proof and both fresh seeds. Preserve failed attempt evidence for review. Staging runs preparation checks only.

## Changes from the predecessor bundle

- `launch` and `relaunch` call `Win32_Process.Create` through an `InParameters` instance and `ExecMethod_`. They read `ReturnValue` and `ProcessId` by name, then verify the new PID's creation time and exact command line through WMI.
- The launcher mutex stays held until `Create` returns and the PID is verified. The oracle is released before `Create`. `CustodyLauncher.py` waits up to 120 seconds for that handoff.
- Every launch writes `Launches/<UTC>-<id>-<kind>/Intent.json` before `Create` and `Result.json` after it. A failed attempt keeps its error result. A retry never overwrites earlier evidence.
- `rollback` is idempotent and resumes from every partial state: drained only, canary rejected, seed failed, install part way, and installed with a failed launch.
  It checks the sentinel, the original fallback and the reclassification before any mutation.
  It copies every live file that it will overwrite, including `GuardCombined.py`, to `Rollbacks/<UTC>-<id>/Retained/` first.
  It archives `Stop.json` into the same attempt directory, and installs only a rollback guard whose local imports are present.
- Reclassification records the evidence-derived ceiling, up to seven workers, independent of current memory. Memory applies only at each selection, so a brief dip never latches. Install and rollback refuse before any mutation when fresh memory does not admit even one worker.
- `canary`, `seed`, `install` and `launch` refuse up front while a cohort on a source without cooperative capture admission has pending or queued capture batches. Run15 on `3d6f8f40a` is such a cohort.
- After a canary memory refusal, rerun the canary. Each attempt retains its own CanaryHostState-* directory. Existing native output blocks a new batch.
- `seed` records a fresh memory admission receipt before each seed cohort and passes `--reserved-memory-mib 6144`.
- AutoGate records the canary worker PID and creation time. A running canary whose worker is not alive, or has no recorded creation time, becomes `interrupted` with a receipt. It holds only its own variant.
- The custody guard honours `Finish` before any deadline handling. It extends a working lease only while the published recovery child is alive with its recorded PID, creation time and command line; an unowned SOLIDWORKS does not extend it. After one hour of overrun it records `OverrunIncident<cycle>` and keeps admission closed only while that owned child lives.

- The catalogue phase stops an attached owned SOLIDWORKS process when one of its windows has been hung for `owned_hung_seconds`. The default is 1200 s. It records the windows in `Lifetime.json` as `owned_hung` and retries the group as `owned_ui_hung`.
  While any owned instance is hung, no new SOLIDWORKS is launched, because every new start stalls at the splash window until the hung one exits. The worker ceiling is unchanged.
  A start that fails to register while a sibling was hung for at least 30 s is retried as `blocked_by_hung_owned` without using one of its group's three attempts, up to six such retries per phase.
- The owned registration-timeout classifier matches the current `SolidOwner` message again. The previous pin required a `global_rot` field that the message no longer has, so each attach timeout failed its group outright.

## Exact operator procedure

Use `D:/Cg27A/Environment/Scripts/python.exe` with pywin32. Set `$Python` to that interpreter and `$Stage` to this directory.
Run each command separately and retain its output. Every mutation requires explicit `--execute`.

```powershell
& $Python -B "$Stage/BundleOps.py" verify
& $Python -B "$Stage/BundleOps.py" inspect
```

`verify` accepts the existing reviewed core drain `Stop.json` for `89b9313db19488db5a471c14b4d5ba56526ffa18` unchanged. Do not request another drain.
Wait for `settled` with `operator stopped admission`. Do not pause, cancel or terminate any process.
Run15 must also reach zero pending and queued capture batches; otherwise `canary` refuses and the old guard must be relaunched through `rollback`.

```powershell
& $Python -B "$Stage/BundleOps.py" canary --execute
& $Python -B "$Stage/BundleOps.py" seed --execute
& $Python -B "$Stage/BundleOps.py" install --execute
& $Python -B "$Stage/BundleOps.py" launch --execute
```

The canary requires all twelve cases accepted. Each seed cohort must pass all six cases. Any failure stops installation and retains evidence.
After `launch`, inspect the newest `Launches/*/Result.json` for the PID, creation time and command, and confirm the published guard incarnation.

## Relaunch

If `launch` or the launch inside `rollback` fails, or the launched guard exits before it publishes, do not reinstall. Run:

```powershell
& $Python -B "$Stage/BundleOps.py" relaunch --execute
```

`relaunch` verifies the bundle and the installed or rolled-back runtime hashes, refuses while `Stop.json` is present, and takes launcher and oracle custody.
It requires no guard, wrapper, catalogue supervisor or SLDWORKS process, zero open attempts and unchanged sealed hashes. It does not require a settled status.
It launches `CustodyLauncher.py` after install or `RunGuardRestored.py` after rollback, and writes a new intent and result receipt pair.

## Rollback

Before installation, run `rollback` directly from any partial state. After a successful launch, first run `drain --execute` and wait for natural settlement.

```powershell
& $Python -B "$Stage/BundleOps.py" rollback --execute
```

Rollback requires the measured zero-attempt and zero-native boundary and launcher/oracle custody. It needs the reviewed `Stop.json` or one archived by an earlier attempt.
It does not require a settled status, so it recovers after a candidate guard that failed, was hard killed with a stale `running` status, or settled for another reason, provided no guard, wrapper, launcher, catalogue supervisor or SLDWORKS process is alive.
It restores the original source and deployment from `RollbackBase/`, installs the reviewed rollback guard with the tested host modules, reclassifies, and relaunches the old wrapper.
Re-running it after any interruption repeats the same restoration in a new attempt directory. If only its launch failed, `relaunch --execute` is sufficient.
If the boundary, predecessor hashes or launcher checks fail, preserve the current owner and stop; never force through custody.

## Evidence and limits

The manifest records old/new runtime SHA-256 values, the predecessor manifest hash, the source pin and the validation counts.
`Evidence/FixSuite/` retains predecessor receipts. The successor pin subdirectory contains its own process-check receipts.
Native acceptance and deployment are unrun. Configured review and GitHub Actions remain separate unavailable evidence.
Seed verifies the accepted canary host before each cohort and holds a read lock until its worker exits.

Seed checks each cohort against its six staged cases and completed, source-bound native capture reports. Install repeats those checks under custody and compares both entries with their sealed files before creating the archive.

Seed and install require readable native checkpoints and content-addressed bundles for every case. Both commands replay the original native measurements and verify the bundle members offline. Preserve the seed runs and their original paths through installation.

A seed may return catalogue exit 2 when portable decoding remains unresolved. Admission requires all six planned native cases and source-bound checkpoint and bundle replay.

Retain each run's SeedWorkerExit.json and CatalogueResult.json through installation. Install revalidates both records under custody.
