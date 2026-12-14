# Select a revolution axis before feature creation

**Superseded:** subsequent native canary observations refuted the mark-4 workaround and showed regressions. Use the [profile-only finding](../../Workers/SolidWorks/Attachment/RevolveFeatureNullReason.md); fresh native acceptance remains open.

The typed builder previously assumed that selecting a sketch also selected its construction axis.
The [vendor API contract](https://help.solidworks.com/2021/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IFeatureManager~FeatureRevolve2.html) requires a separate axis selection with mark 4 or 16.

Incident cut cases returned a null feature after a healthy leading control.
The same incident also contains completed first phases for three other revolution variants.
These observations do not establish that every variant fails or prove the null return's complete cause.

Do not add a separate mark-4 axis selection for these profile sketches.
Keep native acceptance pending until measured controls, geometry, feature history, and dimension edits pass.
See the [recorded analysis](../../../../../re/solidworks/authoring/RevolveAxisSelection.md).
