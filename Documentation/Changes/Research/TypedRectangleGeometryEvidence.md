# Typed rectangle geometry and support evidence

`SketchRectangleGeometry.Learn` selects exclusively training-owned P01 cases,
derives a closed four-edge rectangle and typed length scalars, and compares
its dimensions, world edges, center, area and support frame with each native
reopen. It freezes the candidate before checking separate training-owned cases.
The geometry uses typed owner and support identities, not fixed file offsets or
feature names.

`FreezeCandidate` and `Project` apply the scoped candidate to raw working parts
through the pinned strict SDK. The result remains provisional and the caller's
source build is an assertion, not an attestation. Projection holds unobserved
support frames, edge directions, and placements without the observed origin
vertex. It does not publish a rule or establish native conversion acceptance.

Offline verification matched 24 saves from four retained cases, including two
support orientations. A fresh process projected the P01 working probe and a
separate previously exposed plane variant; the neighboring circle held. Changed
program and build pins and simulated unobserved directions were rejected. These
probes are not independent validation. No native capture was started.
