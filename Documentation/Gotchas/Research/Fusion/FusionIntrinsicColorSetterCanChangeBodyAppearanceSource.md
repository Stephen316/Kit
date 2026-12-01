# Fusion intrinsic color setter can change the body appearance source

In an independently authored Fusion 2706.1.17 control, editing the
copied task-owned intrinsic ColorProperty changed the active body
color. The intrinsic effective and property colors remained at their
stock values. The reported body source changed from
MaterialAppearanceSource to BodyAppearanceSource. Both accessors
still returned the same native appearance ID.

Record the source enum, body and intrinsic colors, and saved typed
references separately. Inspect all of them after an edit and on
fresh reopen before treating a change as intrinsic propagation.

[Control-only propagation refusal](../../../Changes/Fusion/Adapter/NativeEvidence/FusionStockIntrinsicColorPropagationRefusal.md) ·
[Autodesk appearance source types](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_AppearanceSourceTypes.htm)
