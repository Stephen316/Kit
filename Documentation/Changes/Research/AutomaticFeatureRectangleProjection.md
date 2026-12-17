# Automatic feature rectangle projection

The working compiler now returns `feature_rectangles`, a training-only P03/P04
rectangle candidate and per-source `targets` keyed by source SHA-256. It trains
from the existing exposure store, freezes the typed candidate, and runs its
source-only projection in the pinned working-reader subprocess. Inputs must pass
the existing source-specific build attestation; missing or incompatible build
receipts are held individually. This batch field is available to downstream
working-document consumers, which must preserve its per-owner holds and the
provisional status.

The candidate preserves boss and face-cut sketch entities, dimensions,
constraints, equations, support selections and source provenance. Results do
not establish individual native constraint-reference semantics, exact native
face identity, independent validation, or production acceptance. See
[typed boss and cut rectangle evidence](TypedBossCutRectangleEvidence.md).

Offline verification used the actual exposure database and retained disjoint
P03/P04 controls in a fresh pinned-reader subprocess: P03 returned one
provisional owner, P04 returned two, and a P01 source was held. These controls
were previously exposed and do not qualify independent validation. No native
capture was started.
