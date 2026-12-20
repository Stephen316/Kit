# Compare native parabola lengths with sampled curve speeds

For a supervised sketch capture, inspect the parabola entity's
`length_diagnostic` beside its unchanged `length_mm`. The latter remains
the segment measurement used for qualification. No new retry is authorized
by the diagnostic.

The collector checks the open curve interval and both endpoints in local
sketch coordinates, allowing reversed order. A mismatch leaves the integral
unavailable. On a matching interval it uses eight-point Gauss–Legendre
quadrature over two and four panels. The two endpoint calls and 48 interior
calls require successful packed evaluation status and finite components.
Invalid evaluation arrays fail capture. Samples contain local points in
metres, first derivatives in metres per parameter unit, parameters and
integration weights. Multiply the weighted sum of derivative norms by
1,000 to recover each estimate in millimetres. The difference between
estimates is a convergence diagnostic, without a guaranteed error bound.

The complete collector compiled against the installed interop. Managed
curve doubles for 3 and 5 mm focal distances produced four-panel lengths
of 27.1392802926106 and 22.9558714939264 mm. Reversed endpoints preserved
the result, mismatched endpoints withheld the integral and packed statuses
0 and 2 failed. A separate Python process reconstructed both estimates
from serialized samples. Adding the synthetic diagnostic to seven retained
observations preserved all seven native checker rejections. Fresh native
derivatives and application acceptance remain unverified.
