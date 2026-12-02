# Fusion publication with exact offline measurements

The Fusion writer reports vendor loadability and application usability only when
an offline receipt matches the complete F3D archive it generates. A strict SDK
write or a CLI conversion to F3D requires that receipt. A default SDK write can
still prepare a native candidate. Its result reports both acceptance flags as false.

1. Write a candidate with the default SDK policy.
2. Measure it in Fusion with the [cuboid oracle](../../../../../re/Fusion/LocalOracle/EncoderRoundTrip/README.md).
3. Open the original candidate with strict `open_document`. Supply the parsed
   receipt in `values={"fusion_native_measurement": Receipt}` to
   `write_document(..., allow_carrier=False)`. For the CLI, pass
   `kit convert Candidate.f3d Output.f3d --native-measurement Receipt.json`.

The supported receipt covers one constrained, untapered cuboid. Kit checks
the candidate SHA-256, equivalent independent controls, distinct processes,
body count, feature inventory, bounds, volume, centre of mass, physical
material name, density and mass. It checks
the named height driver, rebuild, restoration and fresh reopen of both saves.
It calculates expected initial and edited geometry from the validated
candidate specification and derives expected mass from solid volume and its
authored density. Native material labels must match exactly. Density in kg/cm³
and mass in kg use absolute and relative tolerances of `1e-12` and `1e-8`.
Position comparisons use an absolute tolerance of
0.0000001 mm. Volume uses 0.00001 mm³. Both use a relative tolerance of 0.00000001.
Both controls must also identify archive bytes distinct from the candidate.
The SDK integration case checks that identical archive digests refuse publication
without changing an occupied destination stream.

The caller determines whether to trust the unsigned offline receipt. Kit
checks the receipt and its binding to the generated data without launching
Fusion. Use an empty, seekable binary stream at position zero for SDK stream
output. Missing or mismatched evidence refuses strict publication before
the destination changes. Independent authoring can generate new data on each
invocation. Measure the saved candidate and re-emit its strict readback.

The [retained measurements](../../../../../re/Fusion/WriterMeasurement/README.md)
document two candidates measured in Fusion 2706.1.17. Both have matching
geometry and a different physical material from their controls. Both receipts
are ineligible for strict publication. Fresh independent controls and candidates
with matching required semantics remain necessary for native qualification.
The shared integration cases cover exact candidate reproduction, SDK and CLI
refusal, destination preservation, absent or invalid material measurements,
wrong driving edits, reused process identity, and occupied streams.

The [solid observation repair](FusionSolidReceipt.md) additionally requires literal boolean solid flags at every candidate and control state. The older retained receipts omit them and remain ineligible.
