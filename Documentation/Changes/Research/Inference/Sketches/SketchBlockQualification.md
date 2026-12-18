# Sketch block qualification

The SOLIDWORKS qualification catalogue accepts the written `sk-block-definition` and `sk-block-instance` cases. They create a `Tab` block from the 10 ? 5 mm rectangle; the instance case requires placements at (0, 0) and (20, 0) mm. Reopened readings include the native definition, insertion point, rectangle, instance positions and transforms, and definition and host identities. Independent checks require the stated rectangle and each transformed instance geometry.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native definition creation, placement, identity and reopening remain unverified; any mismatch fails qualification.

Verification: both shared compiler process cases passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted both cases and rejected altered definition geometry, linked state, instance ownership, placement and transform.
