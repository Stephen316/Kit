# Thin boss depth candidates can select wall thickness

The generic native operation record can surface a different positive length from a thin feature. In 26 of 60 retained saves, its `length_mm` selected the 2 or 3 mm wall thickness while the live axial dimension and reopened body measured 10 or 10.5 mm. Both depth families are stored below the same feature and can occur next to other saved dimension values.

Resolve the axial value through the local display under `moEndSpec_c.f18` and read wall values through the independent `moThinSpec_c.f08` and `f10` paths. Check the signed body bounds in the actual sketch frame against the corresponding authored dimensions. [Retained comparison and exact field paths](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/ThinBossWallExtent.md).
