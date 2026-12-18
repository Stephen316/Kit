# Training-only hole profile geometry

`SketchHoleProfile.Learn(store, baseline, build)` compares a typed hole's local
circle center and radius with source-bound native `SketchHole` and sketch
measurements from two exclusively training-owned `hole-simple` cases. It freezes
the candidate before two disjoint training challenges. An unsupported case is
held and excluded from subsequent projection. Center transfer is restricted to
the coordinates observed during training; the edited samples vary the radius.

`FreezeCandidate` produces a pinned program, and `Project` decodes local circle
geometry from an unseen source with the pinned strict working SDK. It requires a
matching caller-attested build and rejects overlap with inspected evidence.
The retained and working SDKs represent the same hole with different typed
feature and circle forms, both of which are supported in this bounded route.
Support plane, world position and circle construction state remain unverified.
The result is provisional and requires independent unexposed validation before
qualification; native acceptance is not established.

Offline verification used two training cases, two disjoint training challenge
cases and a separate previously exposed hole source, checking its projected
local geometry against its retained native observation in a fresh working SDK
process. A P02 sketch-only control was held. No native capture was started.
