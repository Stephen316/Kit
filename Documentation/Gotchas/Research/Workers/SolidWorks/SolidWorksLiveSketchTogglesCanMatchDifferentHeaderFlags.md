# SOLIDWORKS live sketch toggles can match different header flags

On SOLIDWORKS 34.4.1.1011, the source P03 archive stored a false
ModelHeader sketch-visibility word and the contrast archived true.
Both native documents reported true for swDisplaySketches, false
for swViewDisplayHideAllTypes, and per-feature visibility code 1
with the documented name swVisibilityStateHide.

Measure these observations separately. Use the independent source
itself to compare native presentation. Bind persisted header and
history values with a strict typed reader. The saved two-user
ModelHeader prefix currently refuses that read.

[Native observations](../../../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksSketchVisibilityHistoryLifecycle.md) ·
[SOLIDWORKS visibility states](https://help.solidworks.com/2026/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swVisibilityState_e.html)
