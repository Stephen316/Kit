# SOLIDWORKS loft surface feature data

Solid lofts expose `ILoftFeatureData`, so a caller might expect the same interface for a lofted surface. The vendor [feature type table](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.interop.sldworks~SolidWorks.interop.sldworks.IFeature~GetTypeName2.html) documents no feature data interface for `BlendRefSurface`. Preserve and verify both source sketch parents and measure the resulting surface instead of assuming the solid interface exists. The behavior of an actual reopened surface loft has not been tested for this change.
