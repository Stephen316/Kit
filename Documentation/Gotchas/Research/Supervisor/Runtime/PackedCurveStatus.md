# The final curve evaluation element is a status word

The equal-curvature capture in batch `37aece19d71e3a31` rejected ten
elements when it expected nine. The receipt recorded no nonfinite entries
and did not preserve the status bits.

[ICurve.Evaluate2](https://help.solidworks.com/2025/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ICurve~Evaluate2.html)
returns three coordinates per point or derivative and an additional packed
element. Interpret the low 32 bits of that element as a success code.
Numeric comparison to 1.0 would misread those bits. The observed length
alone cannot prove success.

The installed 2026 help agrees with the packed layout. The installed 2023
and 2025 help packages describe geometry alone. The collector rejects short
arrays. Confirm the runtime and recorded array length before diagnosing
an earlier installation. The documentation difference does not establish
which runtime first returned the extra element.

See [collector verification](../../../../Changes/Research/Supervisor/Runtime/CurveEvaluationStatus.md).
