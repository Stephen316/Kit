# Thin revolution direction depends on profile orientation

An outward recipe does not imply the API's one-direction thin-wall value.
The positive-v open profile produced an inward wall with `ThinType=0` in six measured controls.
The requested model explicitly requires outward thickness.

Use the documented opposite-direction value, `1`, for this oriented profile.
Keep the expected radii unchanged and measure the corrected source before native acceptance.
See the [contract evidence](../../../../re/solidworks/authoring/RevolveThinTransport.md).
