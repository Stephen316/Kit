# Line promotion clears authored state

## Expectation

A parsed closed line ring can appear ready to replace an older sketch projection.
Parsed dimension records can appear to establish complete sketch semantics.

## Actual behavior

At decoder `418054187812fcd21d275d172081b2cc7ef10eaa`, `BindLineLoop` replaces dimensions and constraints with empty tuples.
`CheckLineScope` protects this replacement by refusing nonempty relation managers.
Retained discovery inputs contain dimensions, logical relations and a region with line handles.
The guard therefore prevents authored state loss.

Four fresh offline processes reproduced the refusal across a retained baseline and depth edit.
Depth ownership and an extrusion still project through the existing route.
That result does not prove complete sketch semantics.

## Workaround

Keep the guard until a complete semantic and identity contract qualifies atomic promotion.
Preserve parameters, relation operands, region selection and provenance together.
Use the [source-bound findings and experiment register](../../../../../re/automation/Acceptance/SketchPromotion/Findings.md).
Geometry equality cannot establish identity for coincident entities.
