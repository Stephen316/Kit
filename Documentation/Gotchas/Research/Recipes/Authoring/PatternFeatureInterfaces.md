# Pattern feature interfaces

A caller might use `ILocalLinearPatternFeatureData` or `ILocalCircularPatternFeatureData` for a part feature pattern because their names and count properties resemble the needed interfaces. SOLIDWORKS documents those as component-pattern interfaces. The part feature patterns use [ILinearPatternFeatureData](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ILinearPatternFeatureData.html) and [ICircularPatternFeatureData](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ICircularPatternFeatureData.html).

Verify the actual seed feature, reference axis, spacing, count and resulting instance geometry after reopening; a matching total volume does not establish a feature-pattern history or placement.
