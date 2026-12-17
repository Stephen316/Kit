# Duplicate recipe audit

Revision: `218701b09e38ac8832d59273a0183dc17b3a5c55`  
Catalogue SHA-256: `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`

## Summary

- 289 written recipes and five paired recipes have no repeated IDs; no exact catalogue entry string is assigned to more than one written recipe. No two non-paired written build arrays are exactly identical.
- The selected campaign plan has 312 per-application recipe copies covering 270 IDs; every copy equals its written source.
- Eight exact-name catalogue pairs warrant context review. The design/configuration table pair may be synonymous; design-table display has distinct documented drawing concerns.
- Four held-out overlap candidates include a cross-vendor mirror example with the same 40 mm default and shared intent. Actual leakage remains unverified.

## Method and scope

Read-only rg -l -i recipe inventory over JSON/Python in the requested trees; compared written IDs and entry strings, exact build arrays, equal non-empty parameter maps within SOLIDWORKS families, campaign plan copies and all catalogue names case-insensitively; investigated selected alias and split candidates. JSON paths are zero-indexed; Python sources use symbol/line references. The search matched 454 JSON/Python files in `re/automation`, `re/solidworks`, `re/CadCampaign20261204`, `re/CadCampaignFusionBuilders`, `re/CadCampaignReferenceBuilders`. The complete search inventory appears in the JSON under `coverage.matched_files`; a text match indicates search coverage, not deep review. Detailed sources inspected:

- `re/automation/FeatureRecipeSpecs.json`
- `re/automation/PairSpecs.json`
- `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json`
- `re/CadCampaign20261204/SelectedRecipePlan.json`
- `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py`
- `re/automation/CaptureTools/Catalogue/Fusion/FusionRecipes.py`
- `re/automation/CaptureTools/Catalogue/Recipes/RecipeRows.py`
- `re/automation/CaptureTools/Catalogue/Recipes/RecipeVariants.py`
- `re/automation/CaptureTools/Catalogue/Recipes/RecipeRules.py`
- `re/automation/CaptureTools/Catalogue/Fusion/FusionParams.py`
- `re/automation/CaptureTools/Catalogue/Fusion/FusionSeed.py`
- `re/automation/InferenceGrid/Authoring/ReadCases.py`
- `re/automation/InferenceGrid/RecipeCampaign/RecipePlan.py`
- `re/CadCampaign20261204/HoldoutCases.json`
- `re/CadCampaignFusionBuilders/Cases/Holdout.json`
- `re/CadCampaignFusionBuilders/README.md`
- `re/CadCampaignFusionBuilders/Evidence/NativePreparation.json`
- `re/solidworks/WriterResearch/P03LifecycleWitness/HoldoutIntents.json`
- `Documentation/Changes/Research/Controller/FeatureRecipeSpecs.md`

- Inventory is a text search, not deep semantic review of every matching file; detailed sources are listed separately.
- Near-duplicate and alias detection is heuristic, not exhaustive semantic equivalence; catalogue option domains are unverified.
- Matching scalar values or prose does not prove leakage: capture hashes, execution, authorship, derivation and cross-vendor independence remain unverified.
- Only specified trees and selected documentation were searched; other sources, live CAD and private captures were not audited.
- Written recipes do not establish CAD acceptance or product support.

## Same-scope copies

### campaign-snapshots — keep distinct

All 312 campaign plan embedded recipe objects match the written source; they represent 270 distinct IDs and per-application plan entries, not separate authoritative recipes.

Evidence: `re/CadCampaign20261204/SelectedRecipePlan.json` `$.entries[*].recipe`; `re/CadCampaign20261204/SelectedRecipePlan.json` `$.input_pins`; `re/automation/FeatureRecipeSpecs.json` `$.recipes[*]`

Recommended: Regenerate the pinned plan from the source instead of merging or hand-editing snapshots.

## Similar controls

### sweeps — keep distinct

sweep-boss and sweep-circular-profile both use diameter 4 mm, edited to 6 mm, but use different path geometry and sketched versus profile-less circles.

Evidence: `re/automation/FeatureRecipeSpecs.json` `$.recipes[118]`; `re/automation/FeatureRecipeSpecs.json` `$.recipes[122]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[16].subfeatures[0]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[16].subfeatures[4]`

Recommended: Preserve both catalogue scopes and controls.

### sheet-parameters — keep distinct

sm-base-flange and sm-parameters both start thickness at 1 mm and edit it to 2 mm, but create a flange versus editing a sheet seed and have different bend-radius and K-factor settings.

Evidence: `re/automation/FeatureRecipeSpecs.json` `$.recipes[223]`; `re/automation/FeatureRecipeSpecs.json` `$.recipes[228]`; `re/automation/FeatureRecipeSpecs.json` `$.seeds.sheet`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[32].subfeatures[0]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[32].subfeatures[5]`

Recommended: Keep flange creation and parameter editing separate.

## Different-name alias candidates

### design-configuration-table — needs owner decision

Design table and configuration table have identical options, dependencies, source IDs and empty API anchors in the same family; generic planning records do not establish vendor-level synonymy.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[51].subfeatures[2]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[51].subfeatures[3]`

Recommended: Verify native semantics and ownership before choosing a canonical ID and alias.

### design-table-display — keep distinct

Design table display has drawing/table placement and model-association options and different dependencies from the configuration design table.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[51].subfeatures[2]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[60].subfeatures[9]`

Recommended: Keep definition and display coverage distinct and record their relationship.

## Same-name catalogue candidates

### same-name-centerline — keep distinct

Sketch linear geometry and drawing annotation have different contexts and dependencies.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[6].subfeatures[1]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[58].subfeatures[10]`

Recommended: Retain separate coverage for the distinct contexts.

### same-name-design-study — needs owner decision

Configuration and simulation records have different options; a shared native identity is unverified.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[51].subfeatures[9]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[63].subfeatures[8]`

Recommended: Verify native identity and retain both sets of contextual obligations before deciding whether to alias.

### same-name-geometric-tolerance — needs owner decision

Manufacturing symbol and model-based definition records have overlapping tolerance semantics but different options.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[59].subfeatures[0]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[61].subfeatures[6]`

Recommended: Verify native identity and retain both sets of contextual obligations before deciding whether to alias.

### same-name-intersection-curve — needs owner decision

Sketch transformation and reference curve records have different dependencies; shared naming is insufficient to establish identity.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[12].subfeatures[9]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[31].subfeatures[7]`

Recommended: Verify native identity and retain both sets of contextual obligations before deciding whether to alias.

### same-name-mate-reference — needs owner decision

Reference geometry and assembly context have different options and source IDs.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[3].subfeatures[6]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[43].subfeatures[5]`

Recommended: Verify native identity and retain both sets of contextual obligations before deciding whether to alias.

### same-name-ordinate-dimension — keep distinct

Sketch dimension and drawing annotation have different dependencies and option sets.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[11].subfeatures[5]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[58].subfeatures[3]`

Recommended: Retain separate coverage for the distinct contexts.

### same-name-parting-surface — needs owner decision

Surface modification and mold tooling may describe the same surface with different contextual obligations.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[29].subfeatures[6]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[39].subfeatures[2]`

Recommended: Verify native identity and retain both sets of contextual obligations before deciding whether to alias.

### same-name-surface-from-mesh — needs owner decision

Surface creation and mesh/scan records have different options and dependencies.

Evidence: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[28].subfeatures[6]`; `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `$.families[40].subfeatures[8]`

Recommended: Verify native identity and retain both sets of contextual obligations before deciding whether to alias.

## Held-out overlap candidates

### mirror-cross-vendor — needs owner decision

The same mirror-body written recipe and 40 mm width default are assigned to SOLIDWORKS qualification and Fusion holdout. Both specify the same block seed, YZ mirror and independent bodies. This is a cross-vendor example collision, not proof of native lineage or fitted-rule leakage.

Evidence: `re/automation/FeatureRecipeSpecs.json` `$.recipes[171]`; `re/automation/FeatureRecipeSpecs.json` `$.seeds.block`; `re/CadCampaign20261204/SelectedRecipePlan.json` `$.entries['257848ebd1058142']`; `re/CadCampaign20261204/SelectedRecipePlan.json` `$.entries['28569d188ff2c6dc']`; `re/CadCampaignFusionBuilders/Cases/Holdout.json` `$.cases[0]`; `re/automation/CaptureTools/Catalogue/Fusion/FusionRecipes.py` KFusionRecipes['mirror-body'] lines 56-64; `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py` KRecipeBuilders['mirror-body'] line 11

Recommended: Determine the evaluation's cross-vendor independence boundary and capture lineage; if necessary reserve distinct full tuples and recapture.

### thin-extrude-revolve — keep distinct

Discovery extrude-thin and holdout revolve-thin both use thickness 2 mm and edit to 3 mm, but the extrusion and revolution have different profile geometry and operations. A shared scalar and edit do not prove a matching case.

Evidence: `re/automation/FeatureRecipeSpecs.json` `$.recipes[107]`; `re/automation/FeatureRecipeSpecs.json` `$.recipes[114]`; `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py` KRecipeBuilders['extrude-thin'] lines 252-283; `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py` KRecipeBuilders['revolve-thin'] lines 389-426

Recommended: Keep operations distinct; reserve different values if evaluation targets a shared thickness encoding.

### thin-surface-revolve — needs owner decision

revolve-thin is marked holdout and revolve-surface uses the same XZ line from (10,0) to (10,10), Z axis and 360-degree revolution; one makes a thick solid and one a surface. The surface example's split and capture lineage are unverified.

Evidence: `re/automation/FeatureRecipeSpecs.json` `$.recipes[114]`; `re/automation/FeatureRecipeSpecs.json` `$.recipes[115]`; `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py` KRecipeBuilders['revolve-thin'] lines 389-426

Recommended: If the surface is used for discovery, reserve an independent profile or shared lineage; verify actual captures and affected rule before calling it leakage.

### revolve-holdout-overlap — keep distinct

Two-direction and midplane holdout revolutions use the same radial rectangle (10,0)-(20,10) and a 90-degree control, but different sweep semantics; both are holdout. P05 also lists a separately scoped 90-degree edit with different profile dimensions. These partial overlaps do not establish cross-split leakage.

Evidence: `re/automation/FeatureRecipeSpecs.json` `$.recipes[116]`; `re/automation/FeatureRecipeSpecs.json` `$.recipes[117]`; `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py` KRecipeBuilders['revolve-two-direction'] lines 307-348; `re/automation/CaptureTools/Catalogue/Recipes/RecipeRegistry.py` KRecipeBuilders['revolve-midplane'] lines 350-387; `re/automation/PairSpecs.json` `$.recipes[4].independent_edits[3]`; `re/automation/PairSpecs.json` `$.recipes[4].driving_parameters`

Recommended: Retain distinct operations and verify lineage; select different whole tuples when independent validation requires it.
