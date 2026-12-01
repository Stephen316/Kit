# Fusion body appearance can override a distinct physical appearance

A Fusion 2706.1.17 control with a copied document-local physical material
retained the material's stock intrinsic appearance while its body applied
an independently authored cyan appearance. The strict body color read
returned cyan. The physical appearance retained a separate color and
roughness. The two bindings persisted as distinct typed asset references
in the native archive.

Record the material's intrinsic appearance and the body's active
appearance separately. Exact active appearance does not establish that
both use the same material asset, including after a native save.

[Typed control evidence](../../../Changes/Fusion/Adapter/NativeEvidence/FusionEndpointCyanControl.md) ·
[Autodesk material appearance getter](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_Material_appearance.htm)
