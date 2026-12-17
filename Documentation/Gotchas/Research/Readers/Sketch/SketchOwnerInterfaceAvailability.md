# Sketch owner interface availability

An owning sketch token does not establish a native owner feature through byte comparison.
The installed 34.4.1.1011 interop also has no `ISketch.GetFeature()` method.

Read `ISketchPoint.GetSketch()` or `ISketchSegment.GetSketch()` for each entity.
Query the returned sketch directly for `IFeature`, then read its name and type.
If the interface is unavailable, retain an explicit gap.
Never substitute coordinates, roster position, ID equality or a traversed sketch name.

The [owner scope protocol](../../../../../re/automation/Acceptance/SketchIdentity/OwnerScope.md)
records installed signature evidence, current official references and verification limits.
Compilation cannot establish that every native sketch supports the feature interface.
