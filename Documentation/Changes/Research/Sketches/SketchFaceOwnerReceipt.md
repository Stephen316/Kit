# Sketch face owner receipt

Catalogue program measurement now adds `support_face_owner` to each sketch.
For face support it queries `GetReferenceEntity` and the face's `GetFeature`,
recording the owner name and native type; a missing interface, owner or failed
query produces a held result. Non-face support reports `not_face`. The additive
field leaves the existing support fields intact. Sketch-specific measurement can
call the shared `SketchFaceOwner(ISketch)` helper when assembling its row.

`SketchFaceOwnerEvidence.Compare(sample)` compares a caller-bound P04 native
receipt with the strict typed sketch selection and feature tree. It requires a
matching archive hash and checkpoint, unique healthy native owner, and exact
sketch and owner identity. Missing, malformed, incompatible or contradictory
receipts are held. The caller must independently verify the native receipt and
its binding to the source and build; this comparison does not establish native
acceptance or qualify transfer to another source.

Offline verification compiled the collector helper against the installed interop
assembly without starting SOLIDWORKS. A real previously retained P04 receipt
held because it lacks the new field. A simulated additive receipt matched the
typed boss identity and a contradictory identity held. These simulated fields
are not native measurements and do not establish face-owner acceptance.

Automatic rectangle training consumes this field only after the retained
source, checkpoint and build checks; see [feature rectangle face-owner learning](../Bosses/FeatureRectangleFaceOwnerLearning.md).
