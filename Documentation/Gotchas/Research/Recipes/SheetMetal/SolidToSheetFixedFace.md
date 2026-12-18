# Solid-to-sheet fixed face

Native solid-to-sheet conversion uses a selected fixed face and can also consume selected bend or rip edges. The [native API example](https://help.solidworks.com/2024/english/api/sldworksapi/Insert_Convert_to_Sheet_Metal_Example_CSharp.htm) selects the fixed face before invoking the conversion. The qualification builder selects only the written bottom face and checks its source owner, plane and empty bend and rip selections after reopening. Native selection behavior still requires controlled capture verification.
