# SOLIDWORKS per-family audits

Offline, research-only audits of SOLIDWORKS catalogue families from
`re/solidworks/PlannerCatalog/Sources/FeaturePlan.json`
(sha256 `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`), inspected against upstream
`218701b09e38ac8832d59273a0183dc17b3a5c55`.

## Files

Each audited family `<slug>` (the catalogue ID without `family:`) has three files:

- `<slug>.evidence.json` lists, for each subfeature ID, the cited file, section, kind (`measured capture`,
  `decoder field`, `gotcha`, `change entry` or `hypothesis`) and a one-line claim.
- `<slug>.unresolved.json` lists the fields, streams and records that repository docs or code mark unknown,
  unresolved, opaque or hypothetical. Each record gives the blocking subfeature IDs and the stage (`decode`, `write` or
  `verify`).
- `<slug>.implementation.json` records, for each subfeature ID, the production readers verified by reading `src/`, the
  `SupportMatrix.md` claim, related open upstream pull requests, and the gaps.

Every file carries `_meta` with the family, inspected revision, catalogue digest, method and limitations.

## Coverage

This directory covers 33 of the 68 catalogue families (260 of 585 subfeature IDs). The top-level `Audits/`
files `evidence-index.json`, `unresolved-fields.json` and `implementation-audit.json` cover `document`, `properties`,
`configuration`, `tables`, `state` and `drawing`; they are not duplicated here. The other 29 families have no audit.

| Family | Subfeatures | Evidence entries | Unresolved records | Subfeatures with a production reader |
| --- | ---: | ---: | ---: | ---: |
| `family:sheetbase` | 6 | 22 | 30 | 1 |
| `family:sheetflange` | 8 | 11 | 29 | 0 |
| `family:sheetcorner` | 11 | 12 | 45 | 0 |
| `family:sheetflatten` | 8 | 10 | 20 | 0 |
| `family:sketchedit` | 19 | 5 | 5 | 0 |
| `family:sketchpattern` | 8 | 15 | 10 | 2 |
| `family:extrude` | 8 | 15 | 12 | 6 |
| `family:revolve` | 6 | 17 | 10 | 2 |
| `family:sweep` | 6 | 10 | 5 | 0 |
| `family:loft` | 6 | 12 | 5 | 0 |
| `family:boundary` | 3 | 6 | 4 | 0 |
| `family:prismatic` | 6 | 13 | 11 | 1 |
| `family:holes` | 7 | 16 | 8 | 2 |
| `family:fillet` | 8 | 15 | 7 | 1 |
| `family:chamfer` | 5 | 13 | 6 | 2 |
| `family:thicken` | 3 | 6 | 6 | 0 |
| `family:pattern` | 8 | 22 | 11 | 2 |
| `family:bodyboolean` | 9 | 17 | 7 | 3 |
| `family:bodytransform` | 8 | 16 | 8 | 2 |
| `family:faceedit` | 9 | 15 | 8 | 0 |
| `family:shapedeform` | 6 | 11 | 9 | 1 |
| `family:sketch` | 9 | 24 | 10 | 5 |
| `family:sketchlines` | 10 | 18 | 10 | 3 |
| `family:sketchconics` | 9 | 28 | 10 | 8 |
| `family:sketchsplines` | 6 | 14 | 10 | 1 |
| `family:sketchslots` | 4 | 16 | 5 | 0 |
| `family:sketchdimensions` | 10 | 27 | 6 | 5 |
| `family:sketchrelations` | 16 | 26 | 6 | 3 |
| `family:planes` | 9 | 14 | 7 | 1 |
| `family:reference` | 7 | 22 | 8 | 1 |
| `family:curves` | 8 | 11 | 6 | 0 |
| `family:surfaces` | 7 | 9 | 7 | 0 |
| `family:surfaceedit` | 7 | 9 | 11 | 0 |
| **Total** | **260** | **497** | **352** | **52** |

A production reader here means code that was read at the inspected revision. It may read only part of a feature, and
its scope and refusals are in the implementation file. Many evidence entries are recipe proposals (`hypothesis`).

## Method

The audits read the catalogue, `re/automation/FeatureRecipeSpecs.json`, the recipe drafts and reviews in this directory
tree, the related research and decoding documentation, the production source under `src/`, and the titles, bodies and
changed files of open `TryUniCAD/Kit` pull requests. Each audit checks that its files parse and that every catalogue
subfeature ID for the family appears in its evidence and implementation files.

## Limitations

- No tests, conversions, CAD sessions or native captures were run. No claim here is CAD or test evidence unless it
  cites checked-in measured evidence.
- `Documentation/Reference/Operations/SupportMatrix.md` describes production source `1619f00`, older than the
  inspected revision, and predates the current read-only SOLIDWORKS policy. Its claims are recorded as historical.
  They are not current support or writer authorization.
- Open upstream pull requests are proposed work, not production support at the inspected revision. GitHub's
  changed-file API stops at 3,000 files; audits that needed a larger pull request listed its paths from a fetched head
  instead, or recorded the limit.
- The searches were targeted keyword and source searches and cannot prove absence. An empty evidence or reader list
  means no direct match was found.

## Check the combined coverage

Run `python re/solidworks/RecipeDrafts20261217/Audits/CheckFamilies.py`.
The command writes JSON to standard output. It validates the catalogue hash,
revision metadata, exact family membership and blocker targets before indexing
the six legacy families and every family-specific audit in this directory. In each indexed entry,
a blocking record index is zero-based in the corresponding family unresolved
file. The legacy inventory contains 22 free-text records without explicit
scope IDs and is counted separately. Empty blocker lists do not establish
completion. The tool does not interpret source citations or grant acceptance.

## Check the quotes

Audits whose `_meta` has `"quotes_inline": true` carry, beside each citation, an exact passage of the cited file.
Run `python re/solidworks/RecipeDrafts20261217/Audits/CheckCitations.py` in a clone that contains the inspected
revision. It checks that each passage stands in that file at that revision. A matching quote does not show that the
claim drawn from it is right; that needs a person to read the source.
