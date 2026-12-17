# Unified discovery and validation

SW-AUTO-PIPELINE combines #693 and #743 with the #702 supervisor, #661
precision rules and the #657, #660 and #662 catalogue routes.
The existing research commands remain the entry points. Run CheckDiscovery.py
under InferenceGrid/RecipeDiscovery with the FeaturePlan catalogue, the
scheduling revision and an unused output path. Use separate qualification
and discovery requests. Document demonstrators retain their own discovery
budget and cannot consume qualification cases.

Use IndependentRules.py with a dedicated store and the existing owner
selection to freeze a version 2 baseline. Preserve previous exposure and
refusal history. Run verify against a revision-bound snapshot. Older baselines
lack edit exposure and require a new freeze. RunRefill.py only prepares
inputs for the authorized owner. PlanChallenges.py now uses the finite
precision-safe refill pool for recipes without a width, length or diameter.
It still requires the existing guard, reviewed source and capture allowance.

## Evidence

See re/automation/Acceptance/EditDifferentials/Unified.json. Revision
899f00f8bd replayed 196 generated samples across three modes, six refusal
checks and twelve exposed draft saves. All 47 retained C# sources compiled
against installed interop without a vendor launch. All 203 process checks passed, including replay through the actual planner and exposure database.
A separate replay over 280 edits and 322 variants refused 1204 overlaps
across both directions after closing and reopening the database.

The pre-change supervisor reproduced five registered fields across four
parts. The new freeze inventoried 50836 identities per worker across six
workers in an isolated copy of the historical store. All eleven earlier
validation cases were already reserved. No rule qualified under the new
baseline. Eight new plans covering four slots replayed at the pinned capture
revision. Eight slots remain excluded or parked. Neither live capture nor
whole-document conversion was established. The 325 offline drafts remain
outside the executable written registry and 189 written scopes lack builders.
