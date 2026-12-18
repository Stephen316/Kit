# Reference curve qualification

The SOLIDWORKS qualification catalogue accepts the written `curve-helix`, `curve-spiral` and `curve-xyz` baselines. The helix uses the pinned cylinder and circular sketch, the spiral uses a circular XY sketch, and the XYZ curve is generated from the three specified points. Unsupported variations remain outside this route.

Reopened receipts record the typed curve controls and trimmed curve edges. The independent checker compares the helix and spiral samples against their analytic equations and the helix length against its closed-form prediction. It checks all three XYZ points against both the typed source array and the closest points on the trimmed edge. The helix also requires the unchanged seed mass and bounds. These are research captures and do not establish production CAD acceptance.

Verification: each compiled case passed a fresh-process compilation against installed interop without launching SOLIDWORKS. Synthetic receipt process checks accepted the three controls and rejected an altered measured point. Native creation, source selection, orientation, reopened controls and geometry remain unverified; any mismatch fails qualification.
