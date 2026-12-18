# Sheet metal parameter qualification

The qualification catalogue admits the written `sm-parameters` recipe. It builds the pinned 1 mm sheet seed, then modifies its native sheet-parameter feature to a 2 mm bend radius and K-factor 0.4. The bounded thickness is 1–2 mm and the written edit changes 1 mm to 2 mm through the same parameter owner.

Reopened inspection checks the named sheet-parameter owner, the base and sheet thickness, radius, K-factor, rectangular relief, source profile and absence of bends. Independent box calculations check the solid's volume, centroid and bounds. This qualification route does not establish production CAD support.

The full capture program compiled offline against the installed interop assembly, and both shared process-level sheet checks passed without starting the native application. Synthetic original and edited receipts were accepted; changed owner, thickness, radius, allowance and relief were rejected. Native parameter modification, propagation to the base flange and reopening remain unverified and require controlled capture.
