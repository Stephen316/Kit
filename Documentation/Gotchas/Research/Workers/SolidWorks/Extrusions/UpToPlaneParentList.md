# Up-to-plane reference omitted from the parent list

A strict read of an up-to-plane boss may report termination code 4 and
still omit the selected plane from `native_dependencies`. The retained
feature's parent list contains the seed and sketch IDs. The live plane
reference belongs to the first direction of `moEndSpec_c` and resolves
through `moPlaneRef_w` to a separate local datum ID. Read the typed
reference rather than inferring the selected datum from its name or
ordinal position.

See the [retained projection verification](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/UpToPlaneReference.md).
