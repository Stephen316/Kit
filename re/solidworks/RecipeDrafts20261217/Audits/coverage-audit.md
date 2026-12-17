# Catalogue coverage audit

Source snapshot: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` at `218701b09e38ac8832d59273a0183dc17b3a5c55` (SHA-256 `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`); recipe matches use `re/automation/FeatureRecipeSpecs.json`, and recorded claims use `Documentation/Planning/Links.json#ScopeLinks` and `Documentation/Planning/Generated/{Scopes,Claims,Tasks}.jsonl`. Per-ID evidence and source rules are in the accompanying JSON.

The catalogue has **68 families and 585 subfeatures**; **260** subfeatures have a written recipe and **325** do not. **45** subfeatures have a recorded explicit scope link or exact-ID claim. Written intent does not establish a runnable route or native acceptance. The planning snapshot is dated 2026-12-04, and actual live ownership is unverified; a missing recorded claim is not proof that a scope is free (see `Documentation/Planning/README.md#agent-update-procedure`).

## Ranked drafting candidates

These 31 families have zero written recipes and no recorded explicit scope links or exact-ID claims. Sort: no literal PR name/ID mention first, then largest number of subfeatures, then family name. **Verify current project claims, broad work and related PRs before assignment.** PR mentions are unverified text candidates, not ownership, and absence misses synonyms. Excluded from this ranking are families with even one written recipe or recorded linked claim.

| Rank | Family | ID | Subfeatures | IDs with literal PR mentions | PRs potentially mentioning IDs |
| ---: | --- | --- | ---: | ---: | --- |
| 1 | Import export and interoperability | `family:interchange` | 16 | 0 | none found |
| 2 | Routing | `family:routing` | 15 | 0 | none found |
| 3 | Assembly features and evaluation | `family:assemblyfeatures` | 10 | 0 | none found |
| 4 | Drawing and model tables | `family:tables` | 10 | 0 | none found |
| 5 | Mesh and scan geometry | `family:mesh` | 10 | 0 | none found |
| 6 | Model based definition | `family:mbd` | 10 | 0 | none found |
| 7 | Strict fidelity beyond editable alpha | `family:strictdata` | 10 | 0 | none found |
| 8 | Drawing derived views | `family:viewderived` | 9 | 0 | none found |
| 9 | Drawing view display | `family:viewdisplay` | 9 | 0 | none found |
| 10 | Manufacturing symbols | `family:symbols` | 9 | 0 | none found |
| 11 | Weldment framework | `family:weldment` | 9 | 0 | none found |
| 12 | Custom and extensible features | `family:custom` | 8 | 0 | none found |
| 13 | Mechanical mates | `family:mechanicalmate` | 8 | 0 | none found |
| 14 | Advanced mates | `family:advancedmate` | 7 | 0 | none found |
| 15 | Assembly context and references | `family:assemblyrefs` | 7 | 0 | none found |
| 16 | Assembly repetition | `family:assemblypattern` | 7 | 0 | none found |
| 17 | Assembly representations | `family:assemblyrepresentation` | 7 | 0 | none found |
| 18 | Drawing base views | `family:baseview` | 7 | 0 | none found |
| 19 | Structure system | `family:structure` | 7 | 0 | none found |
| 20 | Weldment cut lists | `family:cutlist` | 6 | 0 | none found |
| 21 | Scan and recognition tools | `family:scantothree` | 5 | 0 | none found |
| 22 | Simulation studies and inputs | `family:simulation` | 16 | 1 | [#121](https://github.com/TryUniCAD/Kit/pull/121), [#240](https://github.com/TryUniCAD/Kit/pull/240), [#242](https://github.com/TryUniCAD/Kit/pull/242), [#245](https://github.com/TryUniCAD/Kit/pull/245), [#247](https://github.com/TryUniCAD/Kit/pull/247), [#516](https://github.com/TryUniCAD/Kit/pull/516), [#600](https://github.com/TryUniCAD/Kit/pull/600), [#602](https://github.com/TryUniCAD/Kit/pull/602), [#607](https://github.com/TryUniCAD/Kit/pull/607), [#609](https://github.com/TryUniCAD/Kit/pull/609), [#610](https://github.com/TryUniCAD/Kit/pull/610), [#611](https://github.com/TryUniCAD/Kit/pull/611), [#613](https://github.com/TryUniCAD/Kit/pull/613), [#617](https://github.com/TryUniCAD/Kit/pull/617), [#627](https://github.com/TryUniCAD/Kit/pull/627), [#652](https://github.com/TryUniCAD/Kit/pull/652), [#660](https://github.com/TryUniCAD/Kit/pull/660), [#662](https://github.com/TryUniCAD/Kit/pull/662) |
| 23 | Dimensions and annotations | `family:annotation` | 12 | 1 | [#121](https://github.com/TryUniCAD/Kit/pull/121), [#611](https://github.com/TryUniCAD/Kit/pull/611), [#612](https://github.com/TryUniCAD/Kit/pull/612), [#631](https://github.com/TryUniCAD/Kit/pull/631) |
| 24 | Motion studies | `family:motion` | 12 | 1 | [#600](https://github.com/TryUniCAD/Kit/pull/600), [#610](https://github.com/TryUniCAD/Kit/pull/610), [#638](https://github.com/TryUniCAD/Kit/pull/638) |
| 25 | Extended product and add in boundaries | `family:extended` | 11 | 1 | [#225](https://github.com/TryUniCAD/Kit/pull/225), [#232](https://github.com/TryUniCAD/Kit/pull/232), [#236](https://github.com/TryUniCAD/Kit/pull/236), [#238](https://github.com/TryUniCAD/Kit/pull/238), [#244](https://github.com/TryUniCAD/Kit/pull/244), [#247](https://github.com/TryUniCAD/Kit/pull/247), [#261](https://github.com/TryUniCAD/Kit/pull/261), [#513](https://github.com/TryUniCAD/Kit/pull/513), [#600](https://github.com/TryUniCAD/Kit/pull/600), [#650](https://github.com/TryUniCAD/Kit/pull/650), [#652](https://github.com/TryUniCAD/Kit/pull/652) |
| 26 | Drawing document and sheets | `family:drawing` | 10 | 1 | [#510](https://github.com/TryUniCAD/Kit/pull/510) |
| 27 | Presentation state | `family:appearance` | 10 | 4 | [#121](https://github.com/TryUniCAD/Kit/pull/121), [#225](https://github.com/TryUniCAD/Kit/pull/225), [#232](https://github.com/TryUniCAD/Kit/pull/232), [#623](https://github.com/TryUniCAD/Kit/pull/623), [#632](https://github.com/TryUniCAD/Kit/pull/632), [#633](https://github.com/TryUniCAD/Kit/pull/633), [#638](https://github.com/TryUniCAD/Kit/pull/638) |
| 28 | History and execution state | `family:state` | 8 | 2 | [#121](https://github.com/TryUniCAD/Kit/pull/121), [#225](https://github.com/TryUniCAD/Kit/pull/225), [#255](https://github.com/TryUniCAD/Kit/pull/255), [#256](https://github.com/TryUniCAD/Kit/pull/256), [#257](https://github.com/TryUniCAD/Kit/pull/257), [#631](https://github.com/TryUniCAD/Kit/pull/631) |
| 29 | Mold tooling | `family:mold` | 8 | 1 | [#250](https://github.com/TryUniCAD/Kit/pull/250) |
| 30 | Selection and topology | `family:selection` | 8 | 1 | [#513](https://github.com/TryUniCAD/Kit/pull/513) |
| 31 | Standard mates | `family:standardmate` | 8 | 2 | [#242](https://github.com/TryUniCAD/Kit/pull/242) |

## Matching, discovery and caveats

- Recipe matching is exact, case-sensitive against each recipe's `entries.solidworks` list; a recipe listing several catalogue IDs explicitly covers each of them. No fuzzy names or inferred aliases are used (`re/automation/InferenceGrid/FeatureSpecs.py#ReadEntries/SpecFor`).
- Live open-PR search checked 101 titles and bodies via `gh pr list -R TryUniCAD/Kit --state open --limit 1000` at 2026-12-17T00:49:17.692Z. Exact display names are text hits, including ambiguous/common words; they may be unrelated. No board-regeneration-only PR was identified or ignored; substantive PRs mentioning regenerated boards were retained. The JSON records every hit and excerpt, and separately records PRs linked to an exact scope by planning, even where wording differs. PR diffs were not systematically searched.
- PR [#644](https://github.com/TryUniCAD/Kit/pull/644)'s supplied `/tmp/recipe-context/pr644.diff#DiscoverRecipes.py` defines a classification for every ID, but its saved `Evidence/Verification.json` contains aggregate counts only: 10 ready, 15 reserved, 235 missing builders and 325 missing written recipes in discovery mode. No per-ID result is retained there. A missing-recipe status inferred from this base's specs remains unverified until branch input parity is established; the other per-ID statuses cannot be recovered from those aggregate counts. Native acceptance is not established.
- No dependency array has an internally duplicated entry, but 1077 prerequisite references are repeated across a family's array and its subfeatures' arrays. This may be intentional inheritance: consumers combining both lists must deduplicate rather than conclude the same prerequisite is distinct work. Source: `FeaturePlan.json#families/dependencies` and `subfeatures/dependencies`; examples are in JSON. 8 display names are duplicated across IDs, so name-only matching is ambiguous.

All links and status stages reflect the recorded snapshot, not independently verified current live claims. The accompanying JSON preserves empty or blocked stages rather than treating them as released. No CAD was run.
