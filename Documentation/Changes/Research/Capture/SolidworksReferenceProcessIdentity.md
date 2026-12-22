# Reference process identity through the held handle

The reference capture path no longer reads the SOLIDWORKS module list to identify its owned process.
On 22 December 2026, the second phase of a reserved run failed in `ProcessModule.get_FileName` during attachment.
No document was open. The failure retired four cases.

## Behavior

- `ReferenceOwner.AttachReference` calls `SolidOwner.Verify` before each lookup of the running object.
- `ReferenceOwner.OwnedAlive` uses the same check for each lifetime observation.
- `SolidOwner.Verify` compares the creation time, session and full image path. It reads the image with `QueryFullProcessImageNameW` through the held launch handle.
- The second-phase receipt reads `executable_file_version` from that image path. It previously used the same module lookup after all measurements.
- A wrong image, creation time or session still gives the `identity_failed` status. An image query failure on a live process gives `observation_failed`. A process that exits during the check gives `process_exited`.
- Attachment refusals now name the field that differs, with the expected and observed values.

The launcher command, its arguments and the receipt fields are unchanged.
Source receipts from earlier revisions do not match the changed files. Prepare a new receipt before a capture.

## Verification

These checks ran on Windows at `83e8e115c477dfe9aa7149fb83c9b1aa31e041ca`:

- `RunReference.py prepare` followed by `RunReference.ps1 -CompileOnly` verified the source pins and compiled all 113 C# sources.
- Nineteen checks passed against real `PING.EXE` and `sleep.exe` processes that used the compiled collector.
- The correct process was accepted, including one started through a short path and one held before its loader ran. The last process had a null `MainModule`.
- A wrong image, creation time and session were refused by `Verify` and gave `identity_failed` in `ObserveWindows`.
- An exited process was refused by `Verify` and `AttachReference`, and gave `process_exited` in `ObserveWindows`.
- The launch handle stayed open and unchanged after the checks.

The mismatch checks supplied a wrong expected value for a real process. They did not use a process from another session.

## Limits

No SOLIDWORKS process was started or attached. Real attachment, the second-phase receipt and the four retired cases remain unverified.
A new native run needs a new source receipt, an independent cohort and the usual owner authorization.

Other capture programs still read the executable version through `MainModule` after they attach.
They are outside the reference path and are unchanged.

See [the module lookup gotcha](../../../Gotchas/Research/Workers/SolidWorks/StartingProcessModuleLookup.md)
and [the identity status gotcha](../../../Gotchas/Research/Workers/SolidWorks/Reference/IdentityStatusMatchesMessageText.md).
