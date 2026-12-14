# SOLIDWORKS midplane termination is not a blind extrusion

## Expectation

The established native extrusion end-condition map contains midplane code 6.
The public reader should preserve that termination intent and symmetric placement.

## Actual behavior

The public projection normalized only blind code 0.
Midplane saves retained `native:6` in the feature and operation attributes.
Their typed extrusion also reported `symmetric: false`.
The native catalogue observations independently reported end condition 6.

## Workaround

Use the repaired reader described in
[midplane termination](../../../../Changes/Solidworks/Inspection/Parts/SolidworksMidplaneTermination.md).
Keep the remaining unresolved receipt entries.
Normalizing this established end condition does not qualify a complete conversion.
