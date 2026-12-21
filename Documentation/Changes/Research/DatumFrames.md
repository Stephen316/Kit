# Origin dependencies across principal planes

Inspect the working reader's origin evidence for `datum`, `datum_id` and
the two `normals` when the origin and extrusion sketch use different planes.
Each typed sketch must reference its own local principal plane and pass
the reader's inverse placement checks. Both local points must be zero and
both frame origins must agree. Keep the datum plane on the origin and the
profile plane on the extrusion's expanded parent inventory.

For a [terminal extrusion](../../Gotchas/Research/TerminalFeatureSpan.md),
`extrusion_record` gives the complete typed object bounds. Additional
provenance must stay inside the unique feature record in the same stream.

Reader `2db4199026dc3` replayed 45 exposed training saves. Measured origin,
profile and expanded extrusion parent lists matched on 25, up from five.
These included eight midplane, ten two-direction and seven up-to controls
(the seed only), with six changes of basis. Ten offset-start and ten thin
saves stayed held. No validation saves were read.

Seven injected placement, axis and span faults held. The 50-entry
[prior roster](OriginPrefix.md) retained its outcomes, as did 18 projection
saves. The relationship proposals are advisory. Other frames and native
conversion remain unverified.
