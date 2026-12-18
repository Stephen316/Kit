# Sheet metal cross-break qualification

The qualification catalogue admits the written `sm-cross-break` recipe. It builds the pinned 1 mm sheet seed and invokes the native cross-break feature on its top face with a one-degree angle. Reopened inspection checks the typed feature, source face identity and plane, angle, radius and generated sketch coverage of the written diagonal. It also checks the sheet parameters and independent unchanged plate volume, centroid and bounds. This qualification route does not establish production CAD support.

The full capture program compiled offline against the installed interop assembly, and all five shared sheet process checks passed without starting the native application. A synthetic receipt was accepted; changed source face, angle, diagonal and mass were rejected. Native feature creation, generated sketch ownership and reopening remain unverified and require controlled capture.
