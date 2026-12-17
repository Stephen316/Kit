# Derived-view edit checks need case selection

## Expectation

A derived-view edit or restoration check might apply to every recipe case.

## Actual behavior

The [derived-view drafts](../../../../re/solidworks/RecipeDrafts20261217/Drafts/viewderived.draft.json) specify the edit sequence starting with example 2. Applying its numeric expectations to another example can produce a misleading comparison. The phase alone does not identify the case.

## Workaround

Bind each edit, recompute and restoration definition to its example 2 ID. Supply the matching `case_id` in the observation record. A phase with no applicable definitions is refused, not passed.
