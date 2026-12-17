# Training-only revolve rectangle geometry

`SketchRevolveRectangle.Learn(store_path, baseline, build)` compares typed
radial rectangle sketch geometry and support frames with retained native
measurements from training-owned `revolve-midplane` and
`revolve-two-direction` cases. It freezes the geometry shape after two disjoint
training cases and challenges it on two further disjoint training cases.
The candidate requires training center variation on both local axes and keeps
unsupported inspected cases out of future projection. It retains only frames
and edge directions actually observed during training.

`FreezeCandidate` produces a pinned program, and `Project(path, source_pin,
program, program_pin, source_build, reader)` runs source-only decoding with the
pinned strict working SDK. Projection holds overlap with training evidence and
incompatible source shape, build, frame or directions. The caller must attest
the build. Results are provisional and preserve four typed edge identities,
vertices, world edges, center, area and support frame. The construction axis,
dimensions and constraints are not qualified or projected. This does not claim
independent validation, native conversion acceptance or production support.

Offline verification used two training cases and two disjoint training
challenges, each with edited native samples, and projected separate previously
exposed controls for both revolve recipes in a fresh pinned-reader process. A
P01 part was held. These controls are not independent validation. No native
capture was started.
