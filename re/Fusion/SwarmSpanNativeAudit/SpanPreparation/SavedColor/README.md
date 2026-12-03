# Saved opaque palettes for public span controls

The [frozen inputs](Plan.json) use two opaque palettes measured in earlier
Fusion saves. Both geometries are new. The holdout covers geometry, expressions
and density. Its gray palette was already measured.

The [model receipt](IntakeModels.json) binds the neutral models to the SDK
revision, material schema, historical report and eight untouched native
control hashes. Its offline reader checks the saved body appearance asset.
For each channel, dividing the byte by 255, rounding once to binary32 and
expanding exactly to binary64 reproduces all eight saved opaque albedos.
The six gray controls distinguish that calculation from multiplying by a
binary32-rounded reciprocal, which yields 0.8000000715255737 for 204.
The two copper-colored controls agree with both calculations. These
observations cover only the two measured opaque palettes.

The prospective controls must match each case's named appearance, effective
RGBA and opaque albedo API property bytes, plus the saved shader values in
the receipt. Earlier native controls saved a surface roughness of 0.1225.
The prospective controls must explicitly match the producer schema's 0.2
and independently match density and geometry. The [geometry expectations](Golden.json)
hold the other driver fixed for each edit and require an exact baseline
restore. The runner validates neutral JSON and reads existing controls
offline. Its only outputs are JSON.

The separate [candidate receipt](PublicCandidateReceipt.json) pins one SDK
archive per model. The exact requested binary64 colors carry the selected
saved binary32 values unchanged. The strict offline checks also matched the
body material link, all owned expression text, both raw driver values, and
the live and saved cap stations. Rechecking the six earlier candidate
archives confirmed their original model and archive hashes. Native
lifecycle acceptance still requires fresh independent controls with the
complete matching finish.
