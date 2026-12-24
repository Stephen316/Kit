# SOLIDWORKS part family audits

Adds offline audits for 27 part families: solid features, sketches, reference geometry, curves and surfaces
(200 catalogue subfeature IDs). They extend the [first six family audits](SolidWorksFamilyAudits.md) and use the same
three files per family in `re/solidworks/RecipeDrafts20261217/Audits/Families/`.

## Behavior

Research data only. No production, supervisor or planning code reads these files. Each citation in the new audits
carries an exact passage of the cited file at revision `218701b09e38ac8832d59273a0183dc17b3a5c55`.

- `CheckCitations.py` is new. It checks that each passage stands in the cited file.
- `CheckFamilies.py` now indexes every audit in the directory instead of a fixed list of six.

## Limitations

- Audits read documents and code. Nothing was captured, converted or run in SOLIDWORKS. While searching for the
  `sketch` audit, one auditor's search printed lines from a P05 path that was out of bounds; the audit does not use them.
- Many evidence entries are recipe proposals and are marked `hypothesis`. An empty list means that the search found
  nothing, not that nothing exists.
- A matching quote does not show that a claim is right. At least three claims per family were compared with their
  sources by a second reader; the others rest on the auditor's reading.
- 29 families, among them assemblies, mates, drawings, weldments and mold, still have no audit.

## Verification

- `python re/solidworks/RecipeDrafts20261217/Audits/CheckCitations.py`: 27 families, 1348 citations, 0 errors.
- `python re/solidworks/RecipeDrafts20261217/Audits/CheckFamilies.py`: exit 0, 315 indexed and 270 unaudited
  subfeature IDs, `native_acceptance` `not_established`.
- The second reader corrected three entries that called an expected value, a reader inventory and a check without a
  native run a measured capture.
