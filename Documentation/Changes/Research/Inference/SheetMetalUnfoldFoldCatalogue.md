# Sheet metal unfold and fold qualification

The qualification catalogue admits the written `sm-unfold` and `sm-fold` recipes. Both build the pinned sheet and edge-flange source. The unfold route selects the base fixed face and source bend for a native UnFold feature; the fold route adds a native Fold feature using the same bend and fixed face.

Reopened inspection checks the typed features and selected bend identities, fixed-face geometry, sheet settings and independent unfolded outline and mass. For fold, it also temporarily suppresses the fold in memory to measure the unfolded intermediate, then restores it and checks the final bent geometry. The developed and bent geometry checks are qualification predictions and do not establish production CAD support.

The full capture program compiled offline against the installed interop assembly, and both targeted process-level checks passed without starting the native application. Synthetic receipts were accepted and changed bend, face, outline, suppression and mass evidence was rejected. Native feature creation, reference ownership, temporary state restoration and reopening remain unverified and require controlled capture.
