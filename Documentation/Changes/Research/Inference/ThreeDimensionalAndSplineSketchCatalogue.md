# 3d polyline and spline qualification

The qualification catalogue admits the written `sketch-3d` and `spline` recipes. The former creates two fixed native 3d sketch lines; the latter creates a fixed native interpolation spline through the four written points. The compiled 3d profile explicitly identifies space rather than a planar support.

Reopened inspection distinguishes 3d sketch ownership and checks the line endpoints and lengths in world coordinates. For the spline it checks the ordered native sketch points and independently obtains the nearest point on the native curve for each point; all must match the written positions. Existing constraints and feature diagnostics remain mandatory. These are qualification tools and do not establish production CAD support.

The complete capture program compiled offline against the installed interop assembly. An offline process accepted synthetic receipts and rejected a changed 3d endpoint and an altered spline curve point. No vendor application was run: native construction, coordinate conventions, curve evaluation, constraints and reopening require controlled capture verification.
