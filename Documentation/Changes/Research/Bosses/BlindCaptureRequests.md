# Prepare frozen blind capture requests

`BlindCaptureRequests.Prepare` converts a pinned blind-control freeze into four
role-ordered P03 owner requests. It verifies case identities, disjoint edit and
variant tokens, planner pins and the owner's request validator. Requests carry
the snapshot and role-specific freeze discriminator used by the resume adapter.
The supplied budget is returned unchanged and preparation does not authorize or
start capture.

An offline smoke prepared four requests from the retained exposure store and real
planner with the P03 owner validator from revision `5ea071aae0c424c0a9181359552063a106b6395b`.
The older validator correctly rejected P03. No native capture was started.
