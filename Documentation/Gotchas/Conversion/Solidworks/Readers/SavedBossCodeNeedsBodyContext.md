# A saved boss operation code needs body context

The saved operation code `0` can appear to mean a join for every boss.
SOLIDWORKS identifies the verified P03 boss as a base feature that creates the
first body, even though its archive carries code `0`.

Keep the saved code in the feature attributes. Use the typed boss and body
context to project the neutral operation when the verified rectangle boundary
applies. [Native base-feature observation](https://github.com/TryUniCAD/Kit/pull/405)
