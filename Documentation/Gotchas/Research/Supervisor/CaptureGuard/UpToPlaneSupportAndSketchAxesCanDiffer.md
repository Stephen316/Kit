# Up-to-plane support and sketch axes can differ

The face support and a sketch on that face can use different in-plane directions. The retained XZ up-to-plane controls preserve the same oriented normal while the sketch reverses both face tangents. The optional profile auxiliary transform accounts for the change of chart. Exact equality between the two raw matrices would discard the supported XZ controls.

Read both saved transforms, check their composition and ensure the sketch origin lies on the selected cap plane. Derive forward distance in the actual sketch frame. [Loader paths and retained reopen comparisons](../../../../Changes/Research/Workers/SolidWorks/Extrusions/UpToPlaneActualExtent.md).
