# Sheet break-corner selection

A sheet-metal break corner takes faces or corner edges as source entities; its chamfer distance is accessed through `IBreakCornerFeatureData`, rather than the ordinary solid chamfer definition. The insertion method returns no feature. The capture therefore selects the seed flange face, finds a unique `BreakCorner` feature, and reopens its typed selection and distance. It refuses missing or ambiguous features and verifies the four resulting chamfer planes. Native execution remains unverified.

See the [insertion API](https://help.solidworks.com/2025/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDoc2~InsertSheetMetalBreakCorner.html) and [entity property](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IBreakCornerFeatureData~Entities.html).
