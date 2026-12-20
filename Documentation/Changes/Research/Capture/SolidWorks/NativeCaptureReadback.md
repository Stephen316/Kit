# Verify boundary and sweep owners and report curve failures

Run the existing registry qualification through the single native owner.
No new flag or allowance is needed. Inspect the capture reason in `Summary.json`
and retain the original receipts with the owner and reader revisions.

- Boundary cuts require a new `NetBlendCut` feature. Bosses and surfaces
  use `NetBlend`. Check the returned feature against the added feature ID,
  even when the insertion method returns null and only the tree identifies it.
  The solid checks report direction counts, thin mode, tangency or profile identity.
- Cut sweeps select the two sketch features with marks 1 and 4 and call
  `InsertCutSwept5`. Verify the definition, mode, profile and path after rebuild.
  Reopen and geometry checks still apply. The open-line thin sweep remains held.
- Reference curve failures report route counts and the failed step before
  detailed messages. A missing route count appears as `?`. A native segment
  count alone cannot qualify geometry.
- Partial ellipse comparison integrates each quadrant adaptively. Failure to
  converge rejects the match. The registry retains the quarter ellipse and
  adds `partial-ellipse-major` from 0 to 270 degrees and
  `partial-ellipse-seam` from 315 to 45 degrees. Both check reopened
  endpoints, length and constraint state under the existing allowance.
  The length tolerance remains 0.000001 mm.

## Verification

The 111 capture sources compiled together against the installed interop.
Recipe compilation passed for the three partial ellipses, boundary boss and cut,
and cut and thin sweeps. The expected arc lengths are 24.221121, 72.663362
and 19.313275 mm for the quarter, major and seam controls respectively.
For five retained curve failures, the route summary fit the 700-character
receipt limit. The retained cut-sweep measurement checker accepted both
archived saves and rejected changed profile, path and cut mode observations.
These checks do not verify a fresh insertion.

Three retained ellipse saves read with reader `2db4199026` and represent one
quarter ellipse. Two eccentric numerical comparisons that failed with fixed
integration agreed with an independent midpoint calculation within 0.000001 mm.
Complementary trims remained rejected. Other native trims, fresh captures
and whole-document conversion remain unverified.
