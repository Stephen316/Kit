# The registration-timeout retry stopped matching its own diagnostic

## Expectation

`DesktopRetryKind` classifies an owned automation registration timeout as `owned_registration_timeout`, and the group then retries within its three attempts.

## Observed behavior

Commit `19a93710f` changed the `SolidOwner.AttachOwned` message to `Owned SOLIDWORKS automation unavailable owned_rot=<n> rejected_calls=<n> process_exited=False`. The classifier still required a `global_rot=<n>` field. Every registration timeout then became an unclassified `RuntimeError`, so its group failed after one attempt with no retry. The retry probe used a hand-written message that still contained `global_rot`, which hid the drift. Bundle `d2278c989` shipped with this defect. In its second canary, 9 of 12 groups failed with no retry.

## Workaround

The classifier accepts both forms. `OwnedHangProbe.py` binds the expected text to the literal message in `SolidOwner.cs` and classifies the PowerShell-wrapped form. Change both files together whenever the message changes.
