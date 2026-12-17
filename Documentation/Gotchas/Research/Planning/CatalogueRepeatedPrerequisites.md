# Catalogue subfeatures repeat family prerequisites

## Expectation

Family dependencies and subfeature dependencies might be separate edges.

## Actual behavior

At revision `218701b0`, the [feature plan](../../../../re/solidworks/PlannerCatalog/Sources/FeaturePlan.json) contains 1,077 subfeature dependency entries that also occur in their own family's dependency array. Counting both arrays as distinct prerequisites overcounts the graph.

## Workaround

Form the union by exact dependency ID per subfeature. Preserve the original arrays as evidence rather than dropping distinct dependencies. This count was checked with `jq '[.families[] | . as $f | .subfeatures[] | .dependencies[] as $d | select($f.dependencies | index($d)) | $d] | length'`.
