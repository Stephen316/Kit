# Planar surface boundary selection

The native planar-surface insertion method requires its boundary entities selected with mark 1. An ordinary unmarked profile selection is not the documented input. The capture uses the marked sketch and checks the reopened `ISurfacePlanarFeatureData` boundary selection as well as the resulting geometry. Native creation and selection recovery remain unverified. See the [insertion API](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDoc2~InsertPlanarRefSurface.html).
