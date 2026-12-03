# Native endpoint cylinder measurement errors

[Evidence.json](Evidence.json) independently recomputes the original cylinder
and each single-driver edit using 55-digit Decimal arithmetic. The radius and
XY center come from the prospective model. The two distances use the separately
frozen binary64 millimeter-literal conversion to native centimeters. For lower
station L, upper station U, radius r and SI density ρ, the native-unit formulas
are πr²(U−L) cm³, 2πr(U−L+r) cm², ρ/10⁶ kg/cm³, mass = volume × density,
and centroid (x, y, (L+U)/2) in centimeters.

The report checks 44 observations from 16 exact dispatches. It verifies the
retained task and observer invocation digests, with separate controls before
and after each independent two-driver edit/restore/fresh-reopen sequence.
The observer requested VeryHighCalculationAccuracy for center of mass, mass,
and density. It used the BRep body’s volume, area, and bounding box accessors
directly. The returned accuracy field was not recorded.
[Autodesk accuracy enum](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_CalculationAccuracy.htm),
[physical property accessor](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_BRepBody_getPhysicalProperties.htm)

The largest relative volume, area, density and mass errors were approximately
4.30e−14, 2.49e−16, 7.96e−17 and 4.30e−14. The maximum absolute centroid
error was 4.65e−11 cm. Both palettes produced two binary-distinct baseline
metric fingerprints across otherwise corresponding stages. Six reported API
AABB upper stations differ by one or three ULPs. All 44 observations retain
exact d1/d3 wire values and literals, and exact planar face, rim, and seam
stations. The report retains individual numeric residuals and every observed
API AABB Z discrepancy. It does not relax the exact cap requirement or qualify
the native material control or public conversion.

Run with Python 3.14 and the private evidence root. Only the compact report
and relative artifact names are tracked. The private root contains the already
recorded archive, stage, plan, and observer files whose hashes are in the report.

```text
python re/Fusion/SwarmSpanNativeAudit/SpanPreparation/MetricEvidence/Audit.py --evidence-root <evidence-root>
```
