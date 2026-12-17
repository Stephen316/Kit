# Offline SOLIDWORKS recipe discovery

For new disjoint authoring cases after retained evidence is exhausted, use
[independent evidence refill](../../Changes/Research/Recipes/IndependentEvidenceRefill.md).
It preserves frozen validation exposure, existing recipe exclusions and parked cohorts.
For follow-up batches, repeat `--slot RULE` on `RunRefill.py` for each selected unqualified rule.
Use the exact frozen registry slot, including `switch/` when present.
Omitting `--slot` considers every frozen rule.
Continue passing all earlier selections through `--reserved`.
The [roundtrip control change](../../Changes/Research/Recipes/RefillRoundtripControls.md) explains numeric selection and offline verification.

## Scope and ownership

Task `A08b-RecipeDiscovery` belongs to Codex on `codex/sw-recipe-discovery-auto`.
It extends the research automation in PR #643.
Dependencies are the existing catalogue, written specifications, builder registry, recipe compiler, and authoring mode guards.
The parent delivery owns supervisor integration, central task registers, and project synchronization.

The exit condition is deterministic inventory and executable case generation through existing validation boundaries.
Native authoring, decoding qualification, and production conversion acceptance remain separate.

## Discover available builders

Use Python 3.14 and the trusted research checkout.
The catalogue must use the existing SOLIDWORKS planning schema.
Choose an unused output path.

```powershell
python -B re/automation/InferenceGrid/RecipeDiscovery/RunDiscovery.py --catalogue re/solidworks/PlannerCatalog/Sources/FeaturePlan.json --output /unused/Inventory.json
```

The report classifies every catalogue feature.

| Status                       | Meaning                                                                  |
| ---------------------------- | ------------------------------------------------------------------------ |
| `ready`                      | The existing builder compiled its default case in the selected mode.     |
| `reserved_capture_mode`      | A builder exists in another explicitly listed mode.                      |
| `missing_written_recipe`     | No written recipe covers this SOLIDWORKS entry.                          |
| `missing_executable_builder` | A written recipe exists without an executable route.                     |
| `invalid_executable_builder` | An existing route failed compilation. The report retains its diagnostic. |

The planner does not interpret recipe prose as code.
It does not infer a builder from a similar feature name.
Discovery never switches to qualification or holdout automatically.

## Generate executable cases

Supply the immutable revision intended for native scheduling through `--revision`.
The report records that supplied revision as `source_revision`.
Content pins identify the actual research source bytes separately.
This command does not prove that the working tree matches the supplied revision.
The existing native source checks must establish that match before dispatch.

```powershell
python -B re/automation/InferenceGrid/RecipeDiscovery/RunDiscovery.py --catalogue re/solidworks/PlannerCatalog/Sources/FeaturePlan.json --revision <full-commit-sha> --mode discovery --grid three-values --limit 128 --output /unused/Generated.json
```

The `authoring_cases` field uses the existing `ReadOverrides` input schema.
Write that field to a separate cases file before native dispatch.
Each case recompiles through `MakeCase` and the existing paired validator or reusable recipe compiler.
Compiled programs are recomputed from parameters rather than accepted as executable overrides.

`three-values` varies one parameter at a time through the existing grid generator.
`baseline` keeps one default case per executable builder.
Aliases share one canonical sample identity and retain their feature list.

Repeat `--seen solidworks:<case-id>` for previously scheduled identities.
Repeat `--exclude <builder-id>` to preserve owner holds or exclusions.
An exclusion also accepts the written recipe identity.
The command returns at most 128 cases and reports the eligible remainder.
Repeat with all returned identities added to `--seen` until the supported builders are exhausted.

`supported_builders_exhausted` means no eligible case remains within the selected mode, exclusions, and parameter grid.
It does not mean that all catalogue features are implemented or decoded.
`generation_errors` retains failures without preventing independent builders from producing cases.
An empty batch with generation failures reports `generation_blocked`.

The output file is created exclusively.
An existing destination causes refusal without replacement.
The process does not start a vendor application or change a controller, supervisor, or source file.

## Callable interface

Add the checkout's `re/automation` and `src` directories to the research process import path.
Use these exact symbols:

- `InferenceGrid.RecipeDiscovery.DiscoverRecipes.DiscoverRecipes(Catalogue, ModeValue="discovery")`
- `InferenceGrid.RecipeDiscovery.GenerateRecipes.GenerateRecipes(Catalogue, Revision, ModeValue="discovery", GridValue="three-values", Seen=(), Excluded=(), Limit=128)`

`Catalogue` is the parsed result of `InferenceGrid.FeatureCatalogue.ReadCatalogue`.
`Seen` contains canonical sample identities.
`Excluded` contains builder or written recipe identities.
`Revision` contains a full lowercase Git SHA.
The functions return JSON-compatible records and preserve their caller's input records.
Run the entry point in a fresh process when source modules change.

Both reports include source content pins and `native_acceptance: not_established`.
Source changes during discovery or generation cause refusal.
Pins do not replace the existing immutable native source checks or ownership controls.

## Verification

The [verification command](../../../re/automation/InferenceGrid/RecipeDiscovery/CheckDiscovery.py) exercises the real discovery process and existing planner boundaries.
It paginates all three modes, recompiles overrides, checks planner parity, and verifies malformed-input and existing-output refusals.
The [change entry](../../Changes/Research/Recipes/SolidWorksRecipeDiscovery.md) records the observed result.

Native execution must still use the existing authoring controller, ownership checks, controls, receipts, and decoder jobs.
The caller must retain unchanged-input suppression and existing holds before dispatch.
This offline layer establishes no new CAD format rule or native conversion support.
