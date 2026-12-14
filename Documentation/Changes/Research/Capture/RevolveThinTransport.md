# Correct thin revolution direction and exact edit transport

The research builder now maps an outward revolution wall to the API's opposite-direction thin-wall value.
The requested radius remains the inner radius. Expected geometry stays unchanged.
This delivery depends on [PR #570](https://github.com/TryUniCAD/Kit/pull/570), which selects the construction axis.

The numeric reader now parses framework decimal values through invariant text before binary64 conversion.
This preserves compiled edit values before millimetre-to-metre conversion.
Exact requested-value acceptance remains unchanged.

The new shared-suite process coverage compiles the capture against registered interop without starting CAD.
It checks actual parsing and serialization against incident values and neighboring representable inputs.
All 209 focused process and registered-interop checks passed locally on Windows with Python 3.14 in 343.78 seconds.
Black and Markdown formatting checks passed for the changed files.
Native geometry acceptance remains pending an allocated oracle boundary.

See the [findings and deployment limits](../../../../re/solidworks/authoring/RevolveThinTransport.md), [thin-wall gotcha](../../../Gotchas/Research/Capture/RevolveThinSide.md), and [numeric gotcha](../../../Gotchas/Research/Capture/DecimalBinaryTransport.md).
