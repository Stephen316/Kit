# A typed radius target can retain a raw operand token

Run04 up-to-geometry captures retain `native:8136:0` in the diameter
constraint's attributes. The typed reference can already point at the
actual circle. Counting the raw string alone as unresolved duplicates
the operand finding.

Use the typed reference, owning scalar, operand index and shared stream
provenance together. Keep the token for traceability. The separate circle
construction mismatch still requires a profile-membership measurement.
See the [reader evidence change](../../../../Changes/Research/Readers/SolidWorks/Readback/RadialOperandEvidence.md).
