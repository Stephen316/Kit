# Fusion intrinsic appearance choice can refuse readback

On Fusion 2706.1.17, a newly copied physical material's document-owned
intrinsic appearance exposed a writable surface albedo color-space
choice. The documented information included the requested option.
Assigning that choice returned control to the caller, but reading the
value immediately afterward did not return the requested choice.

Verify the actual selected value after editing a copied intrinsic
appearance. Retain the native property and appearance ownership
evidence before treating its finish as equivalent.

[Separate control-only refusal](../../../Changes/Fusion/Adapter/NativeEvidence/FusionInheritedAppearanceControlRefusals.md) ·
[Autodesk ChoiceProperty API](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_ChoiceProperty_value.htm)
