# Sheet metal flat pattern qualification

The qualification catalogue admits the written `sm-flat-pattern` recipe. It builds the separately pinned edge-flange and sheet seed, selects the original base's bottom face as the flat-pattern fixed face, and unsuppresses the native Flat Pattern feature. Reopened inspection checks the typed source flange, fixed-face ownership, actual four-edge outline, bend line, sheet parameters and developed solid mass and bounds.

The independent prediction uses the material-inside flange's 18 mm base, 8 mm flange and a 1.5 mm neutral bend radius at 90 degrees, giving a developed length of `26 + 3π/4` mm. This is a qualification prediction and does not establish production CAD support.

The full capture program compiled offline against the installed interop assembly, and all seven shared sheet process checks passed without starting the native application. A synthetic receipt was accepted; changed fixed face, outline, bend line, source length convention and mass were rejected. Native flattening, fixed-face identity, bend-line ownership and developed geometry remain unverified and require controlled capture.
