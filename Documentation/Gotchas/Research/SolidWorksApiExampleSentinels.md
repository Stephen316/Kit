# SOLIDWORKS API help examples supply values outside reflected enums

The SOLIDWORKS 2026 interop assembly represents several option masks as plain
enums and omits the zero value. An exact enum-member check would reject calls
that turn every option off. The reference-plane and boundary-surface C#
examples also use `0` for unused secondary reference constraints and `-1` for
the thin-wall type with thin mode off, respectively.

When auditing a numeric argument, check whether its API parameter is a mask
and compare the literal against examples for the same method and parameter.
Keep examples as evidence for those slots. The enum remains authoritative
for regular enumerated properties such as `ICustomBendAllowance.Type`.

- [InsertRefPlane API help](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertRefPlane.html)
- [InsertNetBlend2 API help](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertNetBlend2.html)
