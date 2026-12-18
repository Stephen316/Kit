# Face chamfer uses fillet data

A caller might expect every chamfer to use `IChamferFeatureData2`. SOLIDWORKS documents offset-face and face-face chamfers through `ISimpleFilletFeatureData2`: initialize the corresponding simple-fillet type and set the cross-section profile to `swFeatureFilletConicRhoZeroChamfer`. See [the native interface documentation](https://help.solidworks.com/2024/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISimpleFilletFeatureData2.html).

Verify the stored profile type, source selections and result geometry after reopening; a fillet-shaped feature name or matching volume alone is insufficient to identify a face chamfer.
