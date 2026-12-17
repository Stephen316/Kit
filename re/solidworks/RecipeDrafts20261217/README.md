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
- `Drafts/History/*.v1.json`: first drafts of document, properties, configuration and tables, before independent review.
- `Audits/`: catalogue coverage, dependency map, duplicate detection, evidence index, unresolved fields and their
  classification, implementation audit, binary structure draft, and independent reviews of the four primary families.
- `Briefs/`: the instructions given to the drafting and audit workers.

## Coverage

35 families, 325 IDs, 325 unverified, 0 skipped. Every file parses; key sets match the catalogue exactly with no
duplicates; every `measured` citation points to an existing file. Document, properties, configuration and tables were
independently reviewed (all entries needed fixes) and revised; `_meta.revision_log` records each change. The other 31
families have not yet had an independent review.

Known exception: in `family:document:origin-and-primary-planes` the held-out plane value repeats an example value because
the control has only three values; the held-out width (71 mm) is unseen.

## Boundaries

These families are outside `FeatureRecipeSpecs.json`; the drafts are not registered there and must not be loaded by
production code. Overlapping bounded claims (for example PR 200 configuration decode, PR 258 equation write, PR 232
material visuals, PR 236 assembly write, PR 644 recipe discovery) are cited in each affected entry's evidence and
unresolved questions. Registration, implementation, licensed capture, decoder inference and qualification remain with
the integration owner.
