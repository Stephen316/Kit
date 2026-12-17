# Catalogue display names do not uniquely identify subfeatures

## Expectation

A subfeature display name might identify one catalogue scope.

## Actual behavior

At revision `218701b0`, eight display names in the [feature plan](../../../../re/solidworks/PlannerCatalog/Sources/FeaturePlan.json) each occur under two different IDs, including Centerline and Design study. Name-only matching is ambiguous across families.

## Workaround

Match the complete case-sensitive catalogue ID, not the name. The duplicate-name count was checked with `jq '[.families[].subfeatures[] | {id,name}] | group_by(.name) | map(select(length>1)) | length'`.
