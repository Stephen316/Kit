# Independent catalogue evidence requires the accepted mode

A fresh-process report can describe a legacy accepted case whose receipt has
a native verification flag but no verification mode. The report's mode does
not supply that missing case attestation. Earlier standalone capture receipts
could omit this field.

Keep the report observations and the independent source inventory gap for
those receipts. Current standalone captures record the verifier's mode in
the accepted case. The decoder requires an explicit matching fresh-process
mode before it qualifies the observations as independent.

[Observed review finding](https://github.com/TryUniCAD/Kit/pull/471#discussion_r4811179741)
