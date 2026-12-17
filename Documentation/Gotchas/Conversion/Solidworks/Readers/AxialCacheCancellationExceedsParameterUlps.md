# Axial cache cancellation exceeds parameter ULPs

A presentation cache can differ from its authored depth by more than two units in the last place.
The retained 1.1875 mm depth source stores endpoint Z values of 8 mm and 9.1875 mm.
Subtracting those binary64 coordinates produces the saved cache three ULP below the exact authored parameter.
The separate cache-array element still equals the parameter exactly.

Validate the cache against its typed reference geometry and preserve the authored parameter as the driving length.
Do not enlarge a parameter-relative tolerance or copy a cache into the parameter.
The bounded geometric check requires axial, aligned endpoints constructed from the authored length.
Unexplained nearby values remain refused.
See the [source-bound finding](../../../../../re/solidworks/records/AxialDepthCache.md) and [replay procedure](../../../../../re/automation/Acceptance/DepthCache/README.md).
