# Audit circular span native derivatives

`Audit.py` reads an immutable circular span intake packet, its generation
receipt, its source campaign manifest and the native runner's stage files.
It uses the specified clean Kit SDK checkout to inspect the archives. The
auditor writes a JSON report to stdout. It never starts Fusion, sends
requests to the oracle, modifies evidence or publishes a conversion.

```text
python re/Fusion/SwarmSpanNativeAudit/Audit.py Evidence/NativeIntake.json Evidence/NativeRaw --sdk KitCheckout --sdk-revision EXACT_COMMIT
```

Use Python 3.14 and the repository's locked SDK dependencies. Repeat
`--case CASE_NAME` to audit selected rows. With no selection the command
checks all rows, including their offline evidence while native execution
is pending. Exit 0 means the selected evidence passed the automated
audit. Exit 3 means at least one selected case still needs native stage
evidence. Exit 1 means a selected case failed a check.

The audit verifies original archive, candidate and saved derivative
SHA-256 digests, exact native script and dispatch bindings, raw report and
transport digests, Fusion build and executable identity, and distinct
process IDs. It compares each healthy control and candidate observation
before and after rebuild. The independently captured source cylinder
fixes the radius and lateral center. The requested driver and recorded
probe fix the edited axial bounds. The auditor independently recomputes
volume, area and center and checks each distance role in isolation.

The physical and visual asset IDs come from the strict source archive.
Both independent process-health controls must report matching effective
material and appearance names and IDs. Candidate, edit, restore and
reopen observations must preserve those identities. Density must match
the source material and mass must match the validated volume times that
density. Each saved derivative must also pass the strict SDK graph,
parameter, material and geometry checks. Controls have their own
geometry expectations. Their material forms a parity check.

For a recovered case, the last control must be the explicit
`ControlAfterRecovery` stage. The auditor verifies custody of the original
trailing control as historical evidence and uses the recovery control to
close the sequence. Each dispatch must reproduce the invocation hash
from the pinned stage source it used. Original stages use retained file
timestamps for chronology. Resumed stages also record submission and
process creation times. Reused PIDs without independent process lifetime
evidence fail the combined audit even when isolated cases pass.

The report keeps the publication review requirement set and native
qualification unset. Final review must verify the authorized provenance
of the unsigned raw measurements and confirm the applicable CAD
criteria and held-out coverage for the exact publication scope.
Retain the original raw bytes. Do not repair a reported digest by
changing a measurement document or a recorded pin.
