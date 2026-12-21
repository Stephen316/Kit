# Trace the support of a nested simple hole

Run the strict working reader. Inspect the document's
`relationships.support_hold.cap_candidate` for `hole_id`, `hole_prefix`,
the profile and producer, and `start.binding`. Use `cap_probe_hold` to
diagnose an unsupported case. The [hole profile boundary](../../Gotchas/Research/HoleProfileSpan.md)
requires a separate graph traversal. Only a simple hole immediately
after its extrusion is in scope. The existing hole reader checks the
owner, single profile child, body selector, end record and root boundary.
The [extrusion face check](FaceCapBinding.md) then uses the same circle,
chooser, ordered perimeter and placement checks for the embedded sketch.
The strict timeline must agree on both inputs and the attached sketch.

Offline replay at `f62f4feadc` with reader `2db4199026dc3` recovered
advisory bindings on 13 previously held training saves across hole-simple,
hole-depth-qualification and hole-support-qualification. Seven extrude-up-to
saves supplied comparison cases including XZ and YZ rotations. All 20
agreed with measured centers, radii, oriented normals and transforms.
The preexisting hole and extent extractors reproduced their prior outputs.
Eighteen injected conflicts withheld the candidate. Projection regression
results remained unchanged on 18 saves. The strict working runner reused
all 20 checkpoints on resume. It retained 13 hole and seven dimension
support holds in both runs.

Keep the support hold and original document. The observed face index,
native numeric id and archive occurrence have separate meanings. No
reverse extrusion, independent validation or native acceptance is claimed.
