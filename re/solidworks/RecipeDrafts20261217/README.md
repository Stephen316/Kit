# Offline SOLIDWORKS recipe drafts (2026-12-17)

Proposed, **unverified** recipe specifications for all 325 catalogue subfeatures that had no written recipe in
`re/automation/FeatureRecipeSpecs.json`, plus supporting offline audits. Nothing here has been captured, run in CAD,
converted, or qualified. Every entry has `status: "unverified"`; proposed values, bounds and observations are hypotheses.

## Source

- Inspected revision: upstream `main` at `218701b09e38ac8832d59273a0183dc17b3a5c55`.
- Catalogue: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json`, sha256
  `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`. The file is byte-identical at the assignment
  revision `24c199271b374723ea1ac8c442b90b725a9340ca`.
- The assignment quoted catalogue digest `05dec6e1bb0fd57097ed8fb051831a7989c2b5d891ea833e212cbdf85dadf83a`, which
  matches neither the raw file nor its canonical JSON form. Unresolved; the integration owner should confirm what it hashes.

## Layout

- `Drafts/<family>.draft.json`: one object per family, keyed by exact catalogue ID, plus `_meta`. Each entry has name,
  prerequisites, setup, controls (units and bounds), three examples, holdout, invalid, expected_refusal,
  saved/reopened observations, driving_edit, recompute, restore, evidence (`measured` citations separate from `proposed`)
  and unresolved_questions.
- `Drafts/History/*.v1.json`: every family's first draft, before independent review.
- `Audits/`: catalogue coverage, dependency map, duplicate detection, evidence index, unresolved fields and their
  classification, implementation audit, binary structure draft, and one independent review per family
  (`review-<family>.json`, or `.md` where the reviewer returned its findings as a report instead of a file).
- `Briefs/`: the instructions given to the drafting, audit, review and revision workers.
- `Cases/`: a partial finite-domain audit and provisional single-control case proposals; see its README for coverage and limitations.

## Coverage

35 families, 325 IDs, 325 unverified, 0 skipped. Together with the 260 IDs already in `FeatureRecipeSpecs.json` this
covers all 585 catalogue subfeatures, with no overlap. Every file parses; key sets match the catalogue exactly with no
duplicates; all 15 fields are present in every entry; every `measured` citation (47 distinct files) exists at the
inspected revision.

Every family was independently reviewed against the drafting rules; no entry passed unchanged. Each family was then
revised and `_meta.revision_log` records what changed and any rejected finding. The common fixes were: driving edits
made on the converted output rather than by regenerating from source, numeric tolerances on saved and reopened
observations, held-out values that are not extrapolations of the examples, and invalid cases that reach the converter.

Every held-out case has at least one value unseen in its examples. In 24 scopes an enum or flag control repeats an
example value because the control has too few values (for example `plane=top`, `projection_convention=third-angle`).

## Boundaries

These families are outside `FeatureRecipeSpecs.json`; the drafts are not registered there and must not be loaded by
production code. Overlapping bounded claims (for example PR 200 configuration decode, PR 258 equation write, PR 232
material visuals, PR 236 assembly write, PR 644 recipe discovery) are cited in each affected entry's evidence and
unresolved questions. Registration, implementation, licensed capture, decoder inference and qualification remain with
the integration owner.

## Measurements

The [measurement tools](Measurements/README.md) provide a conservative, partial extraction and offline comparison of unverified draft observations. Most scope/phase requirements still need interpretation; a synthetic comparison pass is not native acceptance.
