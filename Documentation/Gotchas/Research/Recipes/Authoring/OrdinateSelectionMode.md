# Ordinate selection mode

A caller might assume that creating an ordinate group restores normal selection behavior. SOLIDWORKS documents that subsequent selections continue adding dimensions to the group until `IModelDoc2.SetPickMode` is called. The [ordinate API](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDocExtension~AddOrdinateDimension.html) also reports errors as status codes; its documented success code is zero.

Return to pick mode in a `finally` block and verify the actual saved group, values and attached points after reopening. Do not treat successful insertion alone as proof of the intended group.
