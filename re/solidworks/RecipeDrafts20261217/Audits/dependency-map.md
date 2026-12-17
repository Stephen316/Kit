# Catalogue dependency map

## Scope and evidence

Revision `218701b09e38ac8832d59273a0183dc17b3a5c55`; catalogue SHA-256 `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`. Sources: `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` (/waves and /families), `re/automation/FeatureRecipeSpecs.json` (/seeds, /recipes and /scope), and `re/automation/PairSpecs.json` (/recipes). Exact JSON pointers for each graph record are in `dependency-map.json`.

Edges point from prerequisite to dependent. Catalogue dependencies are curated planning data, not verified CAD requirements or evidence of support. Wave is a planning label, not a dependency edge; subfeature containment and parent_id are recorded separately, not treated as prerequisites. All source parent_id values are null. Subfeature tiers use the combined graph of families and subfeatures, not family membership as an implicit edge. Tiers are zero-based Kahn layers; IDs within a tier may be processed concurrently under the recorded edges. Cycles are strongly connected components, not individual cycle paths.

The recipe file has no structured prerequisites field. It has seed references, ordered build prose and five paired-recipe references; seed instructions and build steps are preserved in the JSON but are not guessed into family or subfeature IDs. `none` is a sentinel, not an unresolved seed. `re/automation/PairSpecs.json` resolves the paired references and records P03 depending on P01 and P04 depending on P03. Fusion entry IDs are out of scope for SOLIDWORKS ID validation and remain unverified.

## Results

- 68 families, 585 subfeatures; 125 family and 1077 subfeature prerequisite entries
- 289 recipes, 260 SOLIDWORKS and 83 Fusion entry references; 5 paired references
- 0 family and 0 combined-graph cyclic components; 0 dangling references in checked namespaces; 0 duplicated prerequisite or recipe-entry arrays
- `family:properties` declares `family:document` once in this revision, not twice (`re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `/families/52/dependencies`). The same prerequisite appearing on individual subfeatures is a separate declaration, not a duplicate within the family array.

## Family topological tiers

- Tier 0 (1): `family:document`
- Tier 1 (4): `family:selection`, `family:state`, `family:properties`, `family:extended`
- Tier 2 (5): `family:reference`, `family:faceedit`, `family:mesh`, `family:configuration`, `family:custom`
- Tier 3 (7): `family:planes`, `family:sketch`, `family:shapedeform`, `family:pattern`, `family:assembly`, `family:appearance`, `family:drawing`
- Tier 4 (22): `family:sketchlines`, `family:sketchconics`, `family:sketchslots`, `family:sketchsplines`, `family:sketchrelations`, `family:sketchedit`, `family:sketchpattern`, `family:revolve`, `family:surfaces`, `family:weldment`, `family:assemblyrefs`, `family:standardmate`, `family:assemblypattern`, `family:assemblyfeatures`, `family:assemblyrepresentation`, `family:baseview`, `family:annotation`, `family:tables`, `family:routing`, `family:simulation`, `family:interchange`, `family:strictdata`
- Tier 5 (16): `family:sketchdimensions`, `family:sweep`, `family:loft`, `family:boundary`, `family:surfaceedit`, `family:thicken`, `family:curves`, `family:structure`, `family:cutlist`, `family:scantothree`, `family:advancedmate`, `family:mechanicalmate`, `family:viewderived`, `family:viewdisplay`, `family:symbols`, `family:mbd`
- Tier 6 (4): `family:extrude`, `family:holes`, `family:sheetbase`, `family:motion`
- Tier 7 (6): `family:fillet`, `family:chamfer`, `family:prismatic`, `family:bodyboolean`, `family:sheetflange`, `family:sheetcorner`
- Tier 8 (3): `family:bodytransform`, `family:sheetflatten`, `family:mold`

## Subfeature topological tiers

Counts align with combined family/subfeature tiers. Full subfeature IDs and combined tiers are indexed in `dependency-map.json` under `/subfeature_graph`; no IDs are omitted there.

- Tier 0: 8 subfeatures
- Tier 1: 36 subfeatures
- Tier 2: 44 subfeatures
- Tier 3: 61 subfeatures
- Tier 4: 219 subfeatures
- Tier 5: 113 subfeatures
- Tier 6: 33 subfeatures
- Tier 7: 47 subfeatures
- Tier 8: 24 subfeatures

## Minimal prerequisite chains

Each closure includes all recorded transitive prerequisite families. Edges below are its transitive reduction, so redundant direct edges such as document → configuration remain visible in JSON direct_prerequisites but are omitted here. Sibling prerequisites in the same tier are not ordered against each other.

### `family:document`

- Direct prerequisites: none
- Reduced edges: none
- Tiers: [`family:document`]

### `family:properties`

- Direct prerequisites: `family:document`
- Reduced edges: `family:document` → `family:properties`
- Tiers: [`family:document`] → [`family:properties`]

### `family:configuration`

- Direct prerequisites: `family:document`, `family:state`
- Reduced edges: `family:document` → `family:state`; `family:state` → `family:configuration`
- Tiers: [`family:document`] → [`family:state`] → [`family:configuration`]

### `family:tables`

- Direct prerequisites: `family:drawing`, `family:properties`
- Reduced edges: `family:document` → `family:state`; `family:state` → `family:configuration`; `family:document` → `family:properties`; `family:configuration` → `family:drawing`; `family:drawing` → `family:tables`; `family:properties` → `family:tables`
- Tiers: [`family:document`] → [`family:state`, `family:properties`] → [`family:configuration`] → [`family:drawing`] → [`family:tables`]

### `family:state`

- Direct prerequisites: `family:document`
- Reduced edges: `family:document` → `family:state`
- Tiers: [`family:document`] → [`family:state`]

### `family:drawing`

- Direct prerequisites: `family:document`, `family:configuration`
- Reduced edges: `family:document` → `family:state`; `family:state` → `family:configuration`; `family:configuration` → `family:drawing`
- Tiers: [`family:document`] → [`family:state`] → [`family:configuration`] → [`family:drawing`]

## Family graph

Arrows represent only explicit family-level dependencies. The graph contains every family, including standalone nodes.

```mermaid
flowchart LR
  n0["family:document"]
  n1["family:selection"]
  n2["family:state"]
  n3["family:reference"]
  n4["family:planes"]
  n5["family:sketch"]
  n6["family:sketchlines"]
  n7["family:sketchconics"]
  n8["family:sketchslots"]
  n9["family:sketchsplines"]
  n10["family:sketchrelations"]
  n11["family:sketchdimensions"]
  n12["family:sketchedit"]
  n13["family:sketchpattern"]
  n14["family:extrude"]
  n15["family:revolve"]
  n16["family:sweep"]
  n17["family:loft"]
  n18["family:boundary"]
  n19["family:holes"]
  n20["family:fillet"]
  n21["family:chamfer"]
  n22["family:prismatic"]
  n23["family:bodyboolean"]
  n24["family:bodytransform"]
  n25["family:faceedit"]
  n26["family:shapedeform"]
  n27["family:pattern"]
  n28["family:surfaces"]
  n29["family:surfaceedit"]
  n30["family:thicken"]
  n31["family:curves"]
  n32["family:sheetbase"]
  n33["family:sheetflange"]
  n34["family:sheetcorner"]
  n35["family:sheetflatten"]
  n36["family:weldment"]
  n37["family:structure"]
  n38["family:cutlist"]
  n39["family:mold"]
  n40["family:mesh"]
  n41["family:scantothree"]
  n42["family:assembly"]
  n43["family:assemblyrefs"]
  n44["family:standardmate"]
  n45["family:advancedmate"]
  n46["family:mechanicalmate"]
  n47["family:assemblypattern"]
  n48["family:assemblyfeatures"]
  n49["family:assemblyrepresentation"]
  n50["family:motion"]
  n51["family:configuration"]
  n52["family:properties"]
  n53["family:appearance"]
  n54["family:drawing"]
  n55["family:baseview"]
  n56["family:viewderived"]
  n57["family:viewdisplay"]
  n58["family:annotation"]
  n59["family:symbols"]
  n60["family:tables"]
  n61["family:mbd"]
  n62["family:routing"]
  n63["family:simulation"]
  n64["family:extended"]
  n65["family:interchange"]
  n66["family:custom"]
  n67["family:strictdata"]
  n0 --> n1
  n0 --> n2
  n0 --> n3
  n1 --> n3
  n3 --> n4
  n3 --> n5
  n2 --> n5
  n5 --> n6
  n5 --> n7
  n5 --> n8
  n5 --> n9
  n5 --> n10
  n1 --> n10
  n10 --> n11
  n5 --> n12
  n5 --> n13
  n5 --> n14
  n11 --> n14
  n2 --> n14
  n5 --> n15
  n3 --> n15
  n9 --> n16
  n5 --> n16
  n3 --> n16
  n9 --> n17
  n5 --> n17
  n1 --> n17
  n9 --> n18
  n1 --> n18
  n1 --> n19
  n3 --> n19
  n11 --> n19
  n14 --> n20
  n1 --> n20
  n14 --> n21
  n1 --> n21
  n14 --> n22
  n1 --> n22
  n3 --> n22
  n14 --> n23
  n1 --> n23
  n23 --> n24
  n3 --> n24
  n1 --> n25
  n1 --> n26
  n3 --> n26
  n2 --> n27
  n1 --> n27
  n3 --> n27
  n5 --> n28
  n1 --> n28
  n28 --> n29
  n1 --> n29
  n28 --> n30
  n1 --> n30
  n3 --> n31
  n9 --> n31
  n5 --> n32
  n1 --> n32
  n11 --> n32
  n32 --> n33
  n32 --> n34
  n32 --> n35
  n33 --> n35
  n5 --> n36
  n3 --> n36
  n36 --> n37
  n36 --> n38
  n51 --> n38
  n28 --> n39
  n23 --> n39
  n3 --> n39
  n1 --> n40
  n40 --> n41
  n28 --> n41
  n0 --> n42
  n3 --> n42
  n2 --> n42
  n42 --> n43
  n1 --> n43
  n42 --> n44
  n1 --> n44
  n44 --> n45
  n44 --> n46
  n42 --> n47
  n3 --> n47
  n42 --> n48
  n1 --> n48
  n42 --> n49
  n51 --> n49
  n42 --> n50
  n46 --> n50
  n0 --> n51
  n2 --> n51
  n0 --> n52
  n0 --> n53
  n51 --> n53
  n0 --> n54
  n51 --> n54
  n54 --> n55
  n42 --> n55
  n55 --> n56
  n55 --> n57
  n54 --> n58
  n1 --> n58
  n58 --> n59
  n54 --> n60
  n52 --> n60
  n58 --> n61
  n1 --> n61
  n42 --> n62
  n5 --> n62
  n51 --> n62
  n42 --> n63
  n52 --> n63
  n1 --> n63
  n0 --> n64
  n0 --> n65
  n42 --> n65
  n52 --> n65
  n2 --> n66
  n1 --> n66
  n2 --> n67
  n53 --> n67
  n54 --> n67
```

## Reference and duplicate audit

Dangling checks cover family/subfeature dependency IDs, family parent and wave references, SOLIDWORKS recipe entries, named seeds, paired recipes and the two explicit paired-recipe dependency fields. They do not validate Fusion catalogue IDs or infer dependencies from natural language. Full findings and JSON-pointer locations are in `dependency-map.json`.

- No dangling references in the checked namespaces.
- No repeated prerequisite entries within any family/subfeature dependency array, or repeated entry within a recipe catalogue-entry array.

No live CAD or recipe execution was performed; the source labels its option domains unverified. See `re/solidworks/PlannerCatalog/Sources/FeaturePlan.json` `/scope/option_policy` and `Documentation/Changes/Research/Controller/FeatureRecipeSpecs.md` “Limitations”.
