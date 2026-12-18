# Legacy capture claims can omit the nested request

The current native guard includes retained claims that contain a normalized
case without a nested `request`. Those cases still reserve their tokens.
A tangent discovery lookup that indexes the nested request on every claim
fails before it reaches the matching tangent controls.

Keep every normalized case in the exposure check. For tangent discovery
custody, select claims carrying the exact `switch_freeze` binding and each
expected slot. Replay their native reports before creating a validation
plan. See the [tangent qualification handoff](../../../../../Changes/Research/Inference/Offsets/WorkingTangentQualification.md).
