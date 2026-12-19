# Along-curve reference points use percentage units

The perpendicular plane builder passed 0.5 for a midpoint in percentage mode.
The saved reference point was at x = 0.2 mm on the 40 mm seed edge, and the perpendicular plane passed through that point.
The API argument is a percentage of edge length, so pass 50 for a midpoint.
The independent checker still requires x = 20 mm for that seed.
The existing recording still fails incidence. The builder change passed the C# 5 compilation check and awaits native capture.

[Reference point API](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~IInsertReferencePoint.html)
