# Typed circle geometry and support evidence

`SketchCircleGeometry.Learn` selects exclusively training-owned P02 controls,
extracts circle diameter, radius, local and world center, and the typed support
plane and frame from each source, and compares them with the matching native
reopen. It freezes the candidate before checking separate training-owned cases.
The selection follows typed owner and support identities; it does not depend on
feature names or fixed native-file offsets.

`FreezeCandidate` and `Project` support provisional source-only projection via
the pinned strict working SDK. Projection requires an explicit diameter operand
and holds centers and support frames outside the observed training scope. The
caller-provided source build is not independently attested. Results are not a
published decoder rule or native conversion acceptance.

Offline verification compared 20 saves from four retained cases, including two
support orientations, against native circle and frame measurements. All observed
centers were identical, so nonzero centers remain unvalidated. A fresh offline
process projected a separate previously exposed P02 probe on each observed
support orientation; a rectangle held. No native capture was started.
