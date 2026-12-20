# Check curve evaluation status before using geometry

The SOLIDWORKS collector checks the trailing packed status on curve samples
and spline endpoint derivatives. It requires a successful low 32-bit word,
the exact result length and finite geometric components. The closest-point
API has its own layout and does not use this check.

On failure inspect the phase timing for the array length, failed status or
nonfinite component. The change does not recover an inaccessible curve.
Use a supervised repair attempt to verify the affected native measurement.

The full capture library compiled with the installed interop assemblies.
An offline compiled process check exercised zero and two requested derivatives,
both successful and failed status words, nonzero upper words, invalid lengths,
nonfinite coordinates and conversion to millimetres. Native qualification
remains open. The layout follows the installed SOLIDWORKS 2026 API help.
Compatibility with earlier runtimes has not been measured.

See [the packed return layout](../../../../Gotchas/Research/Supervisor/Runtime/PackedCurveStatus.md).
