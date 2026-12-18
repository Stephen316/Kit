# A saved fillet feature span begins after its class header

The typed tangent reader records the `Fillet_c` class marker and the end
of its owner record. The strict working timeline starts its feature payload
after that class header. One retained fillet had a class marker at byte
15057, a timeline span starting at 15071, and a shared record end at 18843.
Comparing the two start offsets directly rejects the matching owner.

Use the class-header boundary already checked by the typed reader, then
require the payload start and record end to match the strict feature span.
Keep the native feature ID, saved single-edge selection and source digest
bound to the same record. See the [working tangent
projection](../../../../../Changes/Research/Inference/Offsets/WorkingQualifiedTangent.md).
