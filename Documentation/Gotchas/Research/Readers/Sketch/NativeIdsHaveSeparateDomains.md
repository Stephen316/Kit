# Native sketch IDs have separate identity domains

Expectation: a native point ID identifies an authored entity throughout a document.

Actual: the official point ID contract guarantees uniqueness only within one sketch
and the point domain. Other types and sketches can reuse the pair. The ID differs
from a persistent reference. Existing capture rows use coordinates for endpoints;
those cannot distinguish separate coincident points. Empty explicit extrusion
contour selection also does not identify an archive region.

Workaround: use the [inventory](../../../../../re/automation/Acceptance/SketchIdentity/README.md).
Keep sketch/type/ID together. Read endpoints and operands directly from native
interfaces. Keep persistent tokens local and record missing API correspondence.
Do not infer identity from coordinates, positions or opaque token bytes. Prove
stability and archive correspondence with separately admitted controls.

Evidence: [official point ID contract](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchPoint~GetID.html)
and installed 34.4.1.1011 type/compile evidence. Native qualification is pending.
