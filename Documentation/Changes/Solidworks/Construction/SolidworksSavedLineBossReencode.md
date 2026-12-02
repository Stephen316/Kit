# Reencode a saved SOLIDWORKS line boss

`convert.adapters.solidworks.ReencodeSavedPart(source, target)` reads and
regenerates one supported vendor-saved `.SLDPRT` without changing the model.
The target path must be unused and its parent must exist. The call returns the
SHA-256 of the completed output. Use `convert.open_document` or `kit decode`
to inspect the features, driving depth and solid before or after reencoding.

The codec supports the ordinary version-19000 single-configuration profile
with one unconstrained closed straight-line loop on the Front Plane and one
positive, one-sided driving blind Boss. It checks the owning feature and
physical native solid. Sources must use the supported saved presentation,
empty custom property scopes, and ordinary metadata. Other histories and
unclassified fields or payloads are refused before the target is created.

The writer preserves typed source configuration, feature references,
dimensions, units, display state and ordinary document metadata. SOLIDWORKS
regenerates the active partition, lightweight model data, display lists
and two preview streams on native save. The SDK reconstructs the analytical
solid from the editable feature graph on readback.

In SOLIDWORKS 34.4.1.1011, the independently authored discovery and held-out
inputs both opened with a solid, accepted an edited driving depth, restored
the original depth and reopened the native saved state in a fresh process.
The witnessed output digests are
`995888f08384f1afa9b525daea4fe4aeb465abf513b0f0229de51cda71474186`
and `475320e6c779d166dd90e93876af6c538d0f505267750a51641e4dcef89f26e8`.
These two files carry the native measurement. The codec returns a content
digest for each new output. The general part writer still requires its
existing exact measurement receipt.

Fresh SDK processes reproduced both native-measured output digests and read
both archives through the strict full and design-only routes. The checks
retained each input digest and confirmed that the writer leaves an occupied
destination intact and refuses a native part with an additional cut.

The native lifecycle summary digests are
`019b2152931ffcdc5600d3735c48c57b67d9c09dd84db95349032d8085d48648`
for discovery and
`cad41ea30ed2247196271779e9b73b88dcddb357a0c039be6a617d28a8bab87d`
for the held-out input.

The shared test suite exercises the same public write path in a fresh process
using a disclosed fixture with synthetic author and local-path metadata. Its
authored geometry and active partition are preserved. The suite checks the
source digest, regenerated member roster, strict readback and target refusal.
It verifies the output's returned digest against its actual bytes, since
compressed bytes can differ between compatible runtime builds. Native
lifecycle evidence remains bound to the two original outputs above.

[Shared test suite case](../../../../tests/Convert/Solidworks/SavedPartMvp/SavedPartMvpTests.py)
[Disclosed public SDK process check](../../../../tests/Convert/Solidworks/SavedPartMvp/CheckSavedPartMvp.py)
[Disclosed and reserved replay custody](../../../../re/solidworks/EncoderBoundary/SavedBasicBossAcceptance.md)
[Adapter usage](../../../Reference/Adapters/Solidworks.md)
