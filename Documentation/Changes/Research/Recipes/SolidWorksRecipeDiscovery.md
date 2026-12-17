# Offline SOLIDWORKS recipe discovery and generation

## Behavior

Task `A08b-RecipeDiscovery` adds an offline inventory and bounded executable case generator above PR #643.
The inventory distinguishes missing written recipes, missing builders, reserved modes, compilation failures, and runnable cases.
Generation uses the existing paired validators, reusable compiler, and parameter grid.
Aliases share canonical sample identities.
Explicit seen identities and exclusions support repeated unattended planning without duplicate cases.

The [guide](../../../Reference/Research/SolidWorksRecipeDiscovery.md) defines the command, callable interfaces, report fields, ownership, and scheduling limits.
No live vendor or supervisor behavior changes in this delivery.

## Verification evidence

Python 3.14 executed the discovery command and process verification against catalogue SHA-256 `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`.
The process check paginated batches of seven through discovery, qualification, and holdout.
All 62 discovery, 27 qualification, and 47 holdout cases matched the existing authoring planner exactly.
Every emitted override recompiled identically through `ReadOverrides` and `BuildAuthorPlan`.
Six process refusals covered invalid mode, zero limit, malformed seen identity, mutable revision label, catalogue pin mismatch, and existing-output preservation.

Each inventory retained all 585 catalogue entries.
The discovery inventory reported ten ready entries, 15 reserved entries, 235 missing executable builders, and 325 missing written recipes.
The [verification module](../../../../re/automation/InferenceGrid/RecipeDiscovery/CheckDiscovery.py) makes the process check repeatable.

## Limits

The supplied scheduling revision is recorded independently from the working source content pins.
Native dispatch must verify the exact immutable source revision through the existing source checks.
The generator never promotes a reserved mode, synthesizes an unsupported builder, or interprets written instructions as code.
Exhaustion is limited to the supported builders and selected grid.
The [exhaustion gotcha](../../../Gotchas/Research/Recipes/SupportedBuilderExhaustion.md) explains the remaining catalogue gaps.

Native authoring, full decoding, new field-rule validation, and all product CAD acceptance remain unqualified by these offline checks.
Current-head PR checks, configured approval, and merge-group acceptance remain separate evidence.
Documentation received source and identifier review. Rendered review and complete standards conformance were not established.
