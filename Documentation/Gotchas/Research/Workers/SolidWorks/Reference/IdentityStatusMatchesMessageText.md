# The identity status depends on exact message text

You can expect `ReferenceOwner.ObserveWindows` to report `identity_failed` for every identity mismatch.
It does so only when the exception message is exactly `Owned lifetime observation identity changed`.
Any other message gives `observation_failed`.

A direct call to `SolidOwner.Verify` in `OwnedAlive` changed that text.
The check still refused a wrong image, creation time and session, but all three gave `observation_failed`.
`RunReference.ps1` skips its forced process stop only for `identity_failed`, so the wrong status can permit that stop.
Its separate creation-time check still applies.

Keep the exact message at the `OwnedAlive` boundary and put the detailed error in the inner exception.
After a change to this check, confirm the status from `ObserveWindows` against a real process.
Do not rely only on the exception from `Verify`.

See [the change and its checks](../../../../../Changes/Research/Capture/SolidworksReferenceProcessIdentity.md).
