# Authoring intent is not native scalar truth

Expected: a pinned authoring plan supplies the scalar value stored in the native archive.

Observed: the plan records the requested value.
The vendor can normalize or clamp that value before saving.
The catalogue result identifies the plan by `inputs_sha256`, rather than the plan file's byte hash.

Pin both the report and authoring-plan bytes.
Check the result's plan identity separately.
Bind each archive to its independent native report before correlation.
Use native readback as scalar truth.
Refuse quantities without a supported readback adapter.

See [investigator behavior and limitations](../../../Changes/Research/Investigator/TypedResearchInvestigator.md).
