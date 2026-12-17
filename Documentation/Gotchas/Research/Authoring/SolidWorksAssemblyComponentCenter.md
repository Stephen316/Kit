# Assembly insertion coordinates identify the component centre

An assembly insertion coordinate can be mistaken for the desired part origin.
SOLIDWORKS documents `IAssemblyDoc.AddComponent5` coordinates as the component
centre, not its origin, and requires the component document to be loaded first.
Origin-sensitive builders must account for that distinction and verify the
resulting component transform after saving and reopening.

This is an API documentation finding, not a measured native capture. See the
[SOLIDWORKS AddComponent5 reference](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAssemblyDoc~AddComponent5.html).
