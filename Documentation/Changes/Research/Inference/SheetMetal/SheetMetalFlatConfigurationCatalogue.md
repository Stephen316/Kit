# Sheet metal flat configuration qualification

The qualification catalogue admits the written `sm-flat-config` recipe. It builds the pinned edge-flange and sheet seed, retains a named bent parent configuration and creates a derived configuration with the native flat pattern unsuppressed. Measurement switches to the bent parent to read its source flange and solid, then restores the derived flat configuration.

Reopened inspection checks the exact configuration roster and ancestry, active configuration and flat-feature suppression in both states. It independently checks the bent flange and the flat outline, bend line, fixed face and developed solid. This is a qualification prediction and does not establish production CAD support.

The full capture program compiled offline against the installed interop assembly, and the scoped process-level flat-configuration check passed without starting the native application. A synthetic receipt was accepted; changed ancestry, suppression state, bent mass and flat outline were rejected. Native configuration creation, state persistence and reopening remain unverified and require controlled capture.
