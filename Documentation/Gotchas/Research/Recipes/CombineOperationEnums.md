# Combine operation enums

A caller might assume that the operation integer passed to `IFeatureManager.InsertCombineFeature` is the same integer read from the resulting `ICombineBodiesFeatureData.OperationType`. They use different enumerations: the [insertion API](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertCombineFeature.html) uses `swBodyOperationType_e`, while the [feature data](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ICombineBodiesFeatureData~OperationType.html) uses `swCombineBodiesOperationType_e`.

Bind both explicitly, then verify the saved operation and source body identities after reopening. A successful call or matching volume alone is not proof of the selected combine operation.
