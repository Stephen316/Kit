# Catalogue sketch face support omits the native owning feature

A face-supported P04 sketch can have a typed historical selection naming an
extrusion, but the retained catalogue reopen receipt alone does not establish
that this is the native face owner. In the retained case
`solidworks:00216fede95ad71f`, the cut sketch reports `support_type: 2` and
`support_name: null`. Its feature tree is flat and does not include feature
parent or child identities. The sketch frame, cut profile, feature names, and
coincident geometry do not independently identify the native support feature.

Keep the typed selection provisional and the native face-owner status
unestablished. A source-bound native semantic receipt that records both the
sketch support face's `GetFeature` result and the relevant feature identities
could support a separate comparison. The existing
[`SolidWorksSemantics.Support`](../../../re/automation/NativeAcceptance/SolidWorksSemantics.py)
collector contains that query, but the catalogue receipt inspected here does not
contain its result. Do not start a native session solely to fill this gap
without the applicable capture authorization.

The catalogue program collector now records an optional `support_face_owner`
receipt for future captures; see [sketch face owner receipt](../../../Changes/Research/Sketches/SketchFaceOwnerReceipt.md).
Existing receipts remain missing this evidence and continue to hold.
