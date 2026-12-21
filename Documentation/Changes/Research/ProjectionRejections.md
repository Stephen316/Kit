# Exclude saved siblings of a rejected projection case

Run the [reserved scorer](ProjectionScoring.md) with the original approved
completion even if it includes a native rejection. Keep the same private
store for every cohort. A completed controller transport with matching
source pins and a recorded case rejection now triggers exclusion before
the complete roster check.

The scorer verifies the sibling bundles against the scheduled cases and
artifact hashes. It records whole archive and resolved stream identities
under `projection-retired` in the private store. The existing conflict
check rejects these tokens across reservations. The scorer still exits
with an error and publishes no score. Repeating the check is idempotent.
A resolution error preserves the verified archive digest and reports the
affected bundle. Inspect any reported omissions before using that store
for further validation.

These exclusions do not update a shared training catalogue. Keep private
outputs isolated. Check [unbundled attempt files](ProjectionAttemptFiles.md) and
[interrupted jobs](InterruptedProjection.md) separately. Invalid transport
and files outside these checks need separate custody review. Never rearm a spent attempt or treat missing evidence as unused.

An offline synthetic four-case replay at a2107c0 used one rejection and
three sibling bundles. Both initial and resumed scoring refused the cohort.
Six archives and six resolved streams were excluded. With two malformed
archives the ledger retained all six archive hashes and four stream hashes.
The controller refused another attempt. The exercise used exposed controls
and no native application or independent measurements.
