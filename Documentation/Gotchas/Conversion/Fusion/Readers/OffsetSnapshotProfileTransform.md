# Offset-start snapshot transforms belong to the profile sheet

## Expectation

A rotated sketch frame might appear to apply to every saved body, or to match the body transform pattern used by independently drafted extrusions.

## Actual behavior

In the measured principal XZ and YZ circular offset cases, the saved profile sheet alone references an explicit identity transform. The saved solid and sketch sheet omit that reference. The solid's carriers already use world coordinates. Applying the sketch placement to the solid again rotates it away from the measured position.

## Workaround

Validate the selected origin plane separately from each saved body role. Reconcile the original live and saved bodies in world coordinates and use the inverse sketch frame only for local geometric checks. Continue to verify both sheet roles and body closure. See the [principal offset reader](../../../../Changes/Fusion/Readers/FusionPrincipalOffsetReader.md) and [native campaign](../../../../../re/Fusion/OffsetStart20261127/README.md).
