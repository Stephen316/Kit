# Closed hem gap

The written `sm-hem` recipe requests a closed hem with a 0.1 mm gap. The documented native hem insertion API makes its gap distance valid for open hems only. A capture must not silently change the request to an open hem or treat the ignored input as measured evidence. The recipe remains unsupported until the intended closed-hem gap can be resolved. See the [hem insertion API](https://help.solidworks.com/2024/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IFeatureManager~InsertSheetMetalHem.html).
