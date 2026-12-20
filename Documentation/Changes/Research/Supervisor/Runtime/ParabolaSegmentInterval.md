# Parabola segment interval

SW-AUTO-PIPELINE ? PR #749

Inspect the sketch entity's length diagnostic during normal catalogue capture. If the open curve extends beyond the sketch segment, the collector now obtains the closest parameter for each measured endpoint. Each projection and its independent evaluation must reproduce the endpoint within the original distance check. Require finite distinct parameters in the curve domain. Integrate over their ordered interval and record both the underlying interval and the interval source.

Both direct and extended domains compiled against local interop and ran with managed doubles for 3 and 5 mm focus distances. Reversing endpoints preserved the result. Coincident endpoints, swapped parameters, nonfinite or out-of-range parameters, short arrays and displaced projections did not produce an integral. Unsuccessful evaluation statuses were rejected. API preflight reported 0 errors and 149 warnings. Raw length acceptance remains unchanged. Fresh application verification is pending.
