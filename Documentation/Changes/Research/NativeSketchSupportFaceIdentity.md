# Native sketch support-face identity

Catalogue program and sketch measurements now include `support_face_identity` for face-supported sketches. The receipt records the native current owner, persistent references when available, the current owner's face enumeration, face geometry, and the uniquely matching selected face as determined by the native identity API. The index is scoped to that enumeration in the same capture. It is not a historical archive occurrence or a portable face identifier. A missing, ambiguous, or failed query is held; non-face support is reported separately. Existing support-owner fields are unchanged.

The native identity receipt does not establish a correspondence to a typed archive face occurrence, and its absence cannot qualify one. Persistent-reference availability is reported independently in each reference. Native geometry and enumeration may change after a rebuild.

The complete catalogue source compiled offline against the installed SOLIDWORKS interop assemblies. No native capture was run for this change, so the behavior on a real face-supported sketch remains to be measured with an authorized capture.
