# Match a deferred sketch to an extrusion face

In the strict working reader, inspect
`relationships.support_hold.cap_candidate.start.binding` for the
[embedded face probe](FaceSupportProbe.md). The optional binding reads
both rectangular caps from the preceding typed extrusion. Its repeated
chooser must point back to the same extrusion and alias the same surfaces
in order. The sketch must match one cap by file object, feature, clock,
occurrence and [ordered perimeter](../../Gotchas/Research/CapBoundaryOrder.md).
The selected face object is local to this archive.

The binding includes the world-to-sketch axes and translation in mm.
Multiply each axis by the world point using a dot product and add the
corresponding translation component. The inverse rigid transform places
the typed circle center in model space. Radius comes from the distance
to its seam. Other callers of the up-to-plane reader retain their prior
output. A failed comparison keeps the support held.

At `6372807387` with reader `2db4199026dc3`, ten exposed saves from five
training recipes matched the second cap. Eight had reopened center and
radius readings to compare. Both sketch-on-face saves also agreed at all
five transform probes. The mirror pair lacked measured circle readback.
Thirteen injected conflicts withheld the candidate. A 17-path fresh and
resumed run retained two file holds and the same strict documents.
The 18 projection regressions retained their prior relationship results.

No independent placement or opposite-face cohort was evaluated. This
does not identify a persistent native face, replace the neutral support,
resolve the full feature history or establish conversion acceptance.
