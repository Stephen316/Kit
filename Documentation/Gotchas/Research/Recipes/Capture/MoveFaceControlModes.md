# Move face offset and translation controls

Native Move Face has separate translation and normal-offset modes. The [native API documentation](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertMoveFace3.html) describes translation as a three-component vector and offset as a distance. The qualification builder records and checks the corresponding native control and original selected face; native behavior still requires controlled capture verification.
