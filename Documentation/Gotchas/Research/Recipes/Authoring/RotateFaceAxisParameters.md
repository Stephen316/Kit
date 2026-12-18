# Rotate face parameter alternatives

The native Move Face API accepts either an angle or six triad rotation parameters. The [API documentation](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertMoveFace3.html) says not to supply both, and specifies selection mark 4 for the rotation axis. The qualification builder uses the triad form and checks the axis and rotation after reopening. Native rotation sign and reference behavior remain unverified.
