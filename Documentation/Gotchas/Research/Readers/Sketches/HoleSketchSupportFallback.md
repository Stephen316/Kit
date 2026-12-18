# Hole sketch support plane can be a stream-order fallback

A face-supported `hole-simple` sketch can be assigned a principal plane by the
retained strict reader's `stream-order` fallback, even when the native sketch
reports a face support at a different world offset. The retained reader can also
mark the hole circle as construction while native reports a nonconstruction
circle. Do not use that support plane or construction flag to place the hole in
world space. The [local hole geometry candidate](../../../../Changes/Research/Sketches/SketchHoleLocalGeometry.md)
compares local center and radius with native evidence and keeps these fields
unverified.

The [exact-source frame route](../../../../Changes/Research/Sketches/ExactSourceHoleSketchFrame.md)
can recover the native frame for a uniquely matched retained source. It does not
correct the working reader's fallback or transfer that frame to a new source.

The [qualification challenge builder](../../../../Changes/Research/Holes/HoleSupportQualificationControls.md)
can prepare disjoint controls varying seed height. These are plans, not captured
native evidence, and they do not establish which face owns an existing sketch.

The [qualification evidence consumer](../../../../Changes/Research/Holes/HoleSupportQualificationConsumer.md)
requires source-bound native support-owner receipts and separate unexposed
validation controls before it can qualify a varied-height candidate.

The [qualification owner preparation](../../../../Changes/Research/Holes/HoleSupportQualificationOwner.md)
uses full normalized case digests for durable claims and leaves native dispatch
under separate authorization.

The [supervised qualification cycle](../../../../Changes/Research/Holes/HoleSupportSupervisedCycle.md)
can dispatch the frozen plan only with explicit pinned owner opt-in and keeps
interrupted charges held for recovery.

The [working cycle attachment](../../../../Changes/Research/Holes/WorkingHoleSupportCycle.md)
uses the pinned capture checkout and stops on repeated progress; it does not
change qualification authorization.

A [qualified support transfer candidate](../../../../Changes/Research/Holes/QualifiedHoleSupportTransfer.md)
can replay frozen training and validation evidence before applying a restricted
typed graph to a build-attested working source. It holds until qualification
exists and does not identify a particular historical face occurrence.

The [working qualified projection handoff](../../../../Changes/Research/Holes/WorkingQualifiedHoleSupport.md)
reconstructs source claim descriptors and revalidates the qualification in the
pinned capture checkout before exposing a support candidate.

The [frozen plan discovery](../../../../Changes/Research/Holes/HoleSupportPlanDiscovery.md)
keeps the original qualification controls after owner claims appear and holds
incomplete reservations rather than selecting replacement controls.

The [qualified working support binder](../../../../Changes/Research/Holes/WorkingQualifiedHoleSupportBinding.md)
can attach a provisional support receipt to the exact serialized document after
the cycle has revalidated its qualification; it does not rewrite the document.
