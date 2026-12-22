# A principal-plane flag is not identity proof

A neutral SOLIDWORKS support plane can have `principal: true` and a
complete-looking transform even when its source record does not prove that
it is one of the three fixed application datums. In the pinned reader,
`PrincipalPlaneA` assigns the first three plane features before the origin
in record order to predefined frames. `Planes` carries that assignment into
`SupportPlane`; it is not an independent decoding of datum identity or pose.

For example, the non-reserved P02 baseline B document at
`/tmp/full2/Output/e045fb6a317cc2a9812d29ad3e7622f1881d92bc31c33cc26245aec32baed8d3/document.json`
links `/feature_timeline/$tuple/14` to `/support_planes/$tuple/0` by native
object 2 and overlapping source provenance. That link establishes a neutral
record association, not the fixed datum's identity. The origin-class label
at `/feature_timeline/$tuple/17` likewise does not establish placement.

Keep the frame and record association visible, but hold principal identity,
placement, and unexplained record bytes until source-owned typed evidence or
independent measurements establish them. Do not infer them from order or a
localized display name.
