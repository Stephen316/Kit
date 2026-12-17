# Written edit numeric round trips

The SOLIDWORKS capture JSON boundary now preserves finite binary64 values through parsing and repeated serialization.
The framework serializer previously converted decimal literals through `decimal` and shortened doubles during output.
Those conversions changed requested edit metadata by one ULP.

`CaptureJson` keeps the existing structural JSON serializer and handles numeric tokens separately.
`BinaryNumber` rounds the exact decimal rational to binary64 using nearest-even rounding.
Output uses invariant `G17` formatting and explicitly preserves negative zero.
Integer schema fields retain their integer types.
No comparison tolerance, edit calculation, unit conversion or native geometry check changes.

The correction applies only to future cohorts created with a new source pin.
Existing cohorts, sealed configurations, checkpoints and receipts must remain unchanged.
Offline metadata replay does not establish native geometry or conversion acceptance.

## Verification

The baseline replay reproduced the recorded failures before the implementation changed.
The regression fixture includes six Run13 mismatches and 22 Run12 mismatches, including all eight reported midplane-revolve cases.
It also retains 532 previously matching edit values.
The broader Run12 scan found additional thin and two-direction recipe mismatches.

The corrected Windows Framework process replay passed 20,562 values in two cultures and two literal forms.
That includes 20,002 edge and seeded random values, scientific notation, signed zero, subnormals and the largest finite double.
The whole-source replay compiled the capture sources and exercised their existing `NumberValue` and repeated `Write` boundaries without CAD activation.
All 128 available Run12 measurement records retained every numeric bit through repeated process serialization.
The existing validator retained 71 accepted outcomes and 57 rejected outcomes with identical diagnostics.
The shared Windows integration test and Python steering check passed with the requested Python environment.
The Windows test uses the existing merge-queue planner, platform shards and completeness report.
PR checks, configured approval and merge-group acceptance remain separate remote gates.
The [sanitized replay evidence](../../../../re/automation/CaptureTools/Catalogue/SolidWorks/NumericReplay/Evidence.json) records the local boundary and fixture hash.

Run the standalone replay from a Windows checkout:

```powershell
python re/automation/CaptureTools/Catalogue/SolidWorks/NumericReplay/Replay.py --report NumericReport.json
```

Use `--interop` with the licensed external interop assembly to compile the complete capture source boundary.
This mode copies that assembly only into an operating-system temporary directory and never starts CAD.
Use `--archive` with an existing run directory for read-only measurement replay and unchanged validator-outcome comparison.
The exact numeric parser rejects nonfinite results and nonzero decimal exponents outside its bounded range of -4096 to 4096.
Finite binary64 round-trip literals fall within that range.

See the [numeric serializer gotcha](../../../Gotchas/Research/Capture/FrameworkNumericRoundTrip.md).
