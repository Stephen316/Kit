# Working qualified hole support binding

`WorkingQualifiedHoleSupport.Bind(entry, folder, cycle_path, cycle_sha256)`
consumes a pinned working cycle artifact and returns a per-document support
receipt. It checks the source and serialized document hashes, the qualified
cycle and proof pins, the source build attestation, and the already bound local
hole profile. It then verifies the serialized hole and boss owners, historical
face-reference roster, seed boundary and plane, exact named seed scalar, and
the derived frame against the qualified graph. The original document is not
rewritten.

The caller must supply the artifact just produced and revalidated by
`WorkingHoleSupport.Attach`; this binder checks that artifact's binding, not
independently replays its native qualification receipts. A successful result is
`provisional`, with a qualified graph candidate for the support owner and an
unestablished exact face occurrence. It is not production publication or native
conversion acceptance. Missing, changed, ambiguous or held evidence produces a
per-document hold.

Offline verification used a synthetic file-bound document, cycle and proof to
exercise the successful binding and rejection of changed face references and
source bytes. The separately inspected real hole source has the corresponding
typed graph, but no varied-height native qualification exists yet, so the
complete positive qualified path remains untested. No native capture was
started.
