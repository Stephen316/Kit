# SOLIDWORKS exchange normal signed zeros

A valid principal-plane frame can yield negative zero in an unused normal
component when computed with a cross product. The SOLIDWORKS object exchange
record uses canonical positive zero for unused normal components. Its
separately written transform basis retains its native signed zeros.

Generate the exchange normal from the verified principal direction with
positive zeros on the other two axes. Keep the basis from the typed datum.
For the saved line boss discovery file this preserved all four regenerated
visual and database sidecars byte for byte.

[Saved line boss codec](../../../../../Changes/Solidworks/Construction/SolidworksSavedLineBossReencode.md)
