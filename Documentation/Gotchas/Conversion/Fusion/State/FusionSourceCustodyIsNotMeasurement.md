# Source custody does not qualify Fusion publication

A complete source record and exact archive re-encoding do not prove application usability.
Public Fusion publication still requires native measurements bound to the exact output bytes.

PR #441's source-attribute process cases expected an unmeasured generated rectangle to publish successfully.
All three entry points correctly refused with `ApplicationUsabilityError` and the `fusion_native_measurement` requirement.
The failure occurred before the cases reached their source-attribute preservation assertions.

Verify exact source custody at the real archive encoder and JSON boundaries.
Separately verify that unmeasured public publication refuses without replacing an occupied destination.
Keep the attributed-source refusal and its diagnostic distinct from the measurement refusal.
Use trusted native evidence for a successful public native publication case.
Do not fabricate measurements or relax the production gate to make a source-custody test pass.

The [integration verification](../../../../Changes/Fusion/Readers/FusionClosureMainIntegration.md) records the failed composition and repair.
