# Sheet metal edge flange qualification

The qualification catalogue admits the written `sm-edge-flange` recipe. It builds the pinned 1 mm sheet seed and requests a 90-degree edge flange along the full top edge, with material inside and a 10 mm outer-virtual-sharp length. Reopened inspection checks the typed feature, selected seed edge, length convention, angle, sheet parameters and the inner and outer bend cylinders.

The independent geometry prediction uses an 18 mm flat base, an 8 mm straight flange and a quarter annulus of radii 1 and 2 mm in cross-section. It checks the resulting body's bounds, volume and centroid. This is a qualification prediction and does not establish production CAD support.

The full capture program compiled offline against the installed interop assembly, and all six shared sheet process checks passed without starting the native application. A synthetic receipt was accepted; changed source edge, length convention, bend radius, area and mass were rejected. Native feature creation, orientation, virtual-sharp interpretation and the predicted geometry remain unverified and require controlled capture.
