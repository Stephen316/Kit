# SOLIDWORKS offline recipe drafts

Adds `re/solidworks/RecipeDrafts20261217/`: proposed recipe specifications for the 325 SOLIDWORKS catalogue subfeatures
(35 families) that had no written recipe, with offline audits that support them.

## Behavior

Research data only. No code, registry, planning, supervisor or production path reads these files. Each draft entry is
keyed by its exact catalogue ID and marked `unverified`, with controls, three examples, an independent holdout, an
invalid case and expected refusal, saved and reopened observations, a driving edit, recompute and restore, cited
evidence, and unresolved questions. See the [directory README](../../../../re/solidworks/RecipeDrafts20261217/README.md).

## Limitations

- No CAD capture, conversion, native acceptance or held-out qualification was performed. All proposed bounds and
  observations remain hypotheses.
- Every family was independently reviewed and revised, but the review checks the drafting rules and cited evidence,
  not CAD behavior.
- The assignment's quoted catalogue digest does not match the catalogue bytes; the drafts record both.
- Live project ownership was checked against `Documentation/Planning/Links.json` and open PR titles and bodies, not every
  open PR diff.

## Verification

Every draft parses as one JSON object. The key sets equal the catalogue subfeature IDs for each family, with no
duplicates or omissions, and none overlaps the 260 IDs already in `FeatureRecipeSpecs.json`. Every entry contains all
required fields, every `measured` citation names a file present at the inspected revision, and every held-out case has
at least one value unseen in its examples. No tests were run.
