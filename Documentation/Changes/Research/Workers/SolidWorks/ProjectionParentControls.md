# Projection parent controls

Four SOLIDWORKS feature-insert recipes isolate projection graph references. `curve-project-source-a` and `curve-project-source-b` build the same two independent sketches and change which sketch the projection selects. `curve-project-plane-a` and `curve-project-plane-b` build the same two offset planes and change the selected sketch's support plane. Each recipe uses the existing feature-insert validation, source hash, native readback, and structure qualification paths. Their empty control sets request a structure capture, not a numeric parameter fit.

The alternatives intentionally share geometry, so names, feature identities and native parent lists must be retained for correlation. They do not vary target face ownership and do not establish serializer grammar by themselves. A coincident-feature selection may be rejected by the vendor; that remains unverified until a guarded capture succeeds. Capture is subject to existing owner admission, budget, source-pin and cleanup controls.

Offline verification loaded the recipe table using the base revision's descriptor validator, generated all four programs and confirmed four distinct source hashes. No native capture or vendor verification was run.
