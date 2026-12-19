# SOLIDWORKS sketch support and edit commands

The catalogue checks sketch support using native feature ownership and plane geometry.
The face checks require the seed owner, its outward face normal and its area. They
allow either surface-normal orientation when the plane offset agrees. The
standalone sketch check distinguishes a datum-plane sketch from a spatial sketch.
A spatial sketch still needs a fully constrained solver state and native endpoint
relations.

For a straight closed profile with construction chords, the checker matches the
authored entities, reconstructs the boundary loop from the non-construction
lines, and checks its area against the native section measurement. It preserves
the raw native region count.

The sketch edit runner reports the API member, arguments, active sketch, operand
types and marks, return value and resulting segment roster on rejection. Trimming
uses two explicitly picked operands, splitting uses the documented coordinate
operation with snapping temporarily disabled, and chamfer uses the native corner
point and equal-distance enum. Block definition creation uses one selection-based
call and verifies its definition roster before inserting instances.

The PowerShell compile check printed `compiled`. API preflight reported zero
errors and 507 warnings. Offline replay accepted nine stored authoring receipts
covering construction, sketch on face, converted edges, block definition and
four fillet cases. The saved 3D sketch receipt still reports solver status 2
and fails the constraint check. Fresh authoring and reopen measurements are
needed to validate the revised command routes, constraint state and block placements.
