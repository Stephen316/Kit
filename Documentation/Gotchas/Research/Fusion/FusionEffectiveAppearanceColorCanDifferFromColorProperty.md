# Fusion effective appearance color can differ from its color property

Fusion 2706.1.17 exposed two different byte colors for the same opaque
appearance on an opened archive. Its documented appearance color API
reported [191, 127, 63, 255]. The underlying opaque albedo color property
reported [191, 128, 64, 255]. Both values persisted through rebuild. A
strict SDK read of the original archive retained exact normalized RGBA
[0.75, 0.5, 0.25, 1].

Pin normalized archive color, native effective appearance color, and the
native color property separately. Freeze independent control parameters
before opening the candidate. A matching color property alone does not
establish an effective appearance match. The two native control saves in
this experiment also stored their RGB using binary32 values, so compare
the strict saved color values directly.

[Both independent controls and original candidate observations](../../../Changes/Fusion/Adapter/FusionPublicAmberAppearanceDiagnostic.md) ·
[Autodesk Color API](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_Color.htm)
