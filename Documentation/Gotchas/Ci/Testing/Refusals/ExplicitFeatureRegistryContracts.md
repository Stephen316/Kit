# Explicit feature registry contracts need matching expectations

## Expectation

A new serialized feature model might appear fully covered when its own SDK/JSON cases pass and public facade exports remain unchanged.

## Observed behavior

`RadiusFillet` was correctly present in the wire registry, but the document and Python compatibility fixtures explicitly listed additional non-facade feature models and omitted it. Both exact-set assertions failed only during candidate acceptance. The 22 strict rim source JSON roundtrips already retained the new feature.

## Workaround

Update explicit expected registry types with the deliberately admitted model and preserve exact value/key checks. Do not derive expected values from the actual registry, remove the model, expand facade exports, or drop the assertion to conceal the discrepancy. Run both complete compatibility modules and positive feature JSON roundtrips before queue enrollment through the [permanent PR preflight](../../../../Changes/Ci/Testing/Refusals/ConversionContractPreflight.md). Full candidate coverage remains required.
