# Chamfer header family is not native API mode

## Expectation

A native SOLIDWORKS chamfer API type and a generic serialized feature-header family may appear to share the integer 1.

## Actual behavior

Sixteen preserved catalogue observations report API type 1, equal_distance false and angle pi/4, while the SDK projects equal_distance with a null feature angle. D2 already retains the authored angle in the parameter graph. The decoder infers equal_distance from a generic name-record family field and its feature projection omits D2.

The fixed 45-degree catalogue recipe cannot distinguish the geometry of angle-distance intent from equal-distance intent. Matching volume at that angle cannot validate the authored mode.

## Workaround and evidence

Keep the semantic interpretation unresolved. Do not equate API enums with serialized headers. Prepare alternate-angle and chamfer-mode controls, independently verify both authored parameters and material moments, and retain healthy controls before promoting a loader-backed rule.

[The preparation record](../../../re/automation/Acceptance/ChamferSemanticControls/README.md) records immutable evidence hashes, the eleven-slot matrix and missing capture capabilities. The current matrix has nine explicitly blocked slots; it does not supply an executable extension or native acceptance.
