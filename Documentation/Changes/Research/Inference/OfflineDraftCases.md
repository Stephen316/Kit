# Offline draft cases

From a full research checkout with draft inputs and cited evidence available, run

    python -B re/automation/InferenceGrid/RecipeDiscovery/RunDiscovery.py --catalogue re/solidworks/PlannerCatalog/Sources/FeaturePlan.json --draft-cases --output DraftDiscovery.json

Choose an unused output path. Discovery checks the original catalogue, draft roster, citations and variation independence. The draft_cases section contains fixed settings, typed control bounds, stable case identities, invalid cases, measurement digests, missing phases and explicit blocks. It retains input hashes without returning the held-out case roster. Inspect the matching entry in Measurements/Definitions.json under re/solidworks/RecipeDrafts20261217 before implementing a builder. Counts describe proposed measurements. Gaps.json still applies even when all phases have at least one check.

At dc18502652d25ac23e8863fb5dd37fcdc335b28d the process emitted 4,576 distinct variations and 1,281 invalid cases for 298 scopes. Another 27 scopes had constraint blocks. Of all 325 scopes, 23 lacked checks in at least one phase. Supplying --revision with draft output was refused without writing a file. These unverified drafts grant no authoring, capture or qualification permission.
