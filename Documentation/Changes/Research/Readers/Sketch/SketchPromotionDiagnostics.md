# Sketch promotion diagnostics

Task `A08c-SketchPromotion` adds offline research automation for the constrained-line-ring boundary.
It leaves the production decoder and its strict guards unchanged.
The [owning register](../../../../Reference/Research/AutomationSteps.md#status-and-ownership) retains the unfinished qualification requirement.

## Behavior and usage

The [procedure](../../../../../re/automation/Acceptance/SketchPromotion/README.md) accepts a trusted decoder revision and a local discovery manifest.
Each input runs through the public reader in two independent Python processes.
The report records source and input hashes, structural inventories and return types.
It requires identical complete document hashes and diagnostic facts across repeats.
Existing output paths, non-discovery declarations and source/input mismatches fail.
Reports omit scalar values, private paths and exception messages.
The caller must authenticate discovery selection through the existing pipeline.

## Actual verification

Decoder `418054187812fcd21d275d172081b2cc7ef10eaa` ran four fresh processes across two retained discovery inputs.
Each input retained its previous complete neutral JSON hash.
Both returned depth and extrusion owners, projected one extrusion, and refused `dims` and `f5d8` during typed promotion.
The [process proof](../../../../../re/automation/Acceptance/SketchPromotion/ProcessProof.json) binds the execution and diagnostic source hashes.
The [findings](../../../../../re/automation/Acceptance/SketchPromotion/Findings.md) identify exact unknown fields and the registered experiment plan.

Two process cases join the complete test suite and existing merge-queue planner.
Both cases passed the local plan and completeness check after the final code changes.
Hosted execution, current-head configured approval and queue acceptance remain pending or unavailable.
The [new gotcha](../../../../Gotchas/Research/Readers/Sketch/LinePromotionClearsAuthoredState.md) explains why widening admission would erase authored state.

## Limits

No generative decoder enhancement qualified from the retained evidence.
No held-out values or layout were inspected for inference.
No live model, analyzer query, native application launch or pipeline charge occurred.
Original166 pipeline charges and the exhausted24-action OwnerTrace attempt remain intact.
Target load, rebuild, body count, volume, centre of mass and driving-edit acceptance remain unmeasured.
No production support boundary or roadmap milestone changes.

The technical review compared claims with pinned source and the actual process report.
The documentation follows the project writing rules.
Complete ASD-STE100 Issue 9 and ISO/IEC/IEEE 2651x conformance remain unverified under the existing conformance matrix.
