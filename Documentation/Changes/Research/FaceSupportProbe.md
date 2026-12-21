# Inspect the embedded face of a deferred sketch

Use the strict working reader and inspect `relationships.support_hold`
in the document entry. When a closed extrusion prefix is followed by
a deferred sketch, the existing up-to-plane profile reader checks the
sketch at that boundary. It requires a local embedded plane, one ordinary
circle, matching placement and four projected boundary edges on one cap.
The strict sketch must identify the same producer as its only input.

A successful `cap_candidate` records the feature ids, prior plane,
typed ranges, occurrence, orientation and origin. Otherwise inspect
`cap_probe_hold`. Only the adjacent profile is probed. Keep the original
hold for every deferred profile. The [fallback plane](../../Gotchas/Research/FaceSupportParent.md)
and [discovery priority](RelationshipDiscovery.md) stay unchanged.

Offline replay on reader `2db4199026dc3` found ten matching producer names
across five exposed repeat pairs. Eight measured circle centers lay on
the candidate planes. Both sketch-on-face saves also agreed on oriented
normal and plane position. Seven altered controls lost their candidates
while retaining the seed evidence. These checks do not prove the unique
native face occurrence, complete parent roster, independent accuracy or
native acceptance.
