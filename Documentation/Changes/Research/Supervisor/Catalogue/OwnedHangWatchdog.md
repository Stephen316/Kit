# Owned SOLIDWORKS hang watchdog

The desktop catalogue phase loop now watches the owned SOLIDWORKS process after it attaches. Every second, it lists the process's top-level windows and calls `IsHungAppWindow`.

- **Hang stop:** when any window of the owned process stays hung for `owned_hung_seconds`, the phase records `owned_hung` in `Lifetime.json` and stops. The default is 1200 s, and the host may set 30 to 1800 s. The record holds the pid, creation time, hung seconds, the hung window count and up to eight windows with title, class, thread and visibility. The existing `stop_owned` path then terminates only that job-owned process. The retry kind is `owned_ui_hung`, and the group retries within its normal three attempts and backoff.
- **Launch hold:** while any owned attached process is hung, `CatalogueDesktop.launch` starts no new SOLIDWORKS. `PhaseScheduling.jsonl` records `hung_owned_launch_hold` and `hung_owned_launch_release`. The worker ceiling is unchanged.
- **Blocked starts:** a start that fails to register while a sibling owned process was hung for at least 30 s records `blocked_by_hung_owned`, with the sibling pid and the hang window. Its retry kind is `blocked_by_hung_owned`. It does not use one of the group's three attempts, up to six such retries per phase. Group `Recovery.json` records these retries under `blocked_by_hung_owned`. The `failures` list and the checkpoint exhaustion proof are unchanged.
- **Classifier fix:** the registration-timeout classifier now accepts the current `SolidOwner` message, which has no `global_rot` field. See [the message drift gotcha](../../../../Gotchas/Research/Workers/SolidWorks/Scheduling/RegistrationTimeoutMessageDrift.md).

Why this matters: a hung attached instance stalls every new start at the splash window. See [the hang gotcha](../../../../Gotchas/Research/Workers/SolidWorks/Scheduling/HungOwnedInstanceStallsStartups.md).

Limits:

- The watchdog does not find or fix why SOLIDWORKS spins. A case that hangs on every attempt still exhausts its group and is rejected.
- A healthy API call that runs longer than the threshold is stopped as a hang.
- Starts that began in the roughly 6 s before the hang was observed can still stall until the hung process is stopped.

Verification on predecessor `b374870f3`: `OwnedHangProbe.py` passed four scenarios through real Windows processes and windows:

- A real window becomes hung after it stops pumping messages.
- A real catalogue phase stops a hung, job-owned process after 8 s, holds a launch during the hang, releases it afterwards, and completes the retry on a healthy process.
- Blocked registration timeouts keep the three-attempt bound.
- The classifier matches the literal `SolidOwner.cs` message.

No SOLIDWORKS process was launched by these checks. Native acceptance is pending a canary.

The successor allows a 12?14 minute P02 operation to finish. The Windows process probe advances the recorded start of a genuine window stall by 840 seconds, then completes the attached author phase. A separate 45-second override exercises expiry and a concurrent blocked registration through the same scheduler.
