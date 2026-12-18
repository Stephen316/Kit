# Working qualified hole support projection

`WorkingHoleSupport.Targets(learning, documents, hole_profiles, snapshot,
sources=None)` builds the exact target mapping for qualified projection. It
selects strict working hole documents with matching provisional local geometry,
owner identity and source-bound build evidence. For owner-report evidence it
reconstructs the original pinned claim descriptors; retained-source evidence is
revalidated by the projection consumer. Per-source failures are returned in
`held`. The optional source list limits selection to the frozen challenge.

`WorkingHoleSupport.Attach` accepts optional `working_reader` and `targets`
arguments together. Once the supervised cycle returns a verified qualified
proof, the attachment invokes `QualifiedHoleSupport.Project` through the same
isolated entrypoint in the pinned capture checkout. It checks the proof pin,
source roster and build attestation before saving projection results alongside
the working qualification artifact. An existing qualification artifact can be
extended once with the projection; conflicting sealed results hold. Omitted
arguments preserve the existing cycle-only behavior.

Offline verification used a real retained hole source and its build attestation
to prepare a target and held a mismatched owner. The disabled attachment and
projection entrypoint held without native calls. A synthetic clean capture
checkout and stub receipts exercised the qualified handoff and artifact upgrade;
this is not native qualification. No varied-height native proof exists yet, so
the complete positive qualified projection remains untested.
