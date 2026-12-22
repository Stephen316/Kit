# Run the SOLIDWORKS capture harness

Use a licensed 64-bit SOLIDWORKS installation with an English part template and Windows PowerShell 5.1. The harness uses the registered SOLIDWORKS COM server. Check the revision it reports before comparing the results to the original SOLIDWORKS 2026 build `34.4.1`.

The [audited authoring source](https://github.com/TryUniCAD/Kit/blob/ea5ae8074eb0ed6d128ac59adc43b438e2ab8d77/re/automation/PairedCaptures/SolidWorksAuthoring/SolidWorksCapture.cs) has SHA-256 `0e90cdfc47f4295e15907505c9870620bb8fab2f82437d57a7f7521c22adb238`. The [historical capture contract](../../Changes/Research/Automation/CaptureHistoryBinding.md) keeps that source fixed and pins the [current capture programme](../../../re/automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs) separately. The [launcher](../../../re/automation/CaptureTools/SolidWorksAuthoring/RunSolidWorks.ps1) resolves the recipe and control from the repository and requires an explicit destination and case.

1. Close or save open SOLIDWORKS work and use an isolated application session. Choose an unused output location outside the repository's capture folders.
2. Run the first phase for an explicit case. Set the interop path to the installed `SolidWorks.Interop.sldworks.dll` for the registered build.

   ```powershell
   powershell.exe -NoProfile -STA -File re/automation/CaptureTools/SolidWorksAuthoring/RunSolidWorks.ps1 -Recipe P01 -Phase first -OutputDirectory C:/Temp/KitCapture -InteropAssembly 'C:/Path/SOLIDWORKS/SolidWorks.Interop.sldworks.dll'
   ```

3. Quit SOLIDWORKS fully after the first phase finishes. Run the same command with `-Phase second`. The harness requires a different application process ID from the first phase and verifies the unchanged baseline-A SHA-256 before continuing.
4. Inspect the new case directory for both baselines, edited and variant parts, `measurements.json`, and `receipt.json`. Keep the original capture bundles and their digests intact. Repeat runs produce new evidence, including new native file hashes.

For discovery use P01, P03, and P04. Keep P02 reserved for circular-sketch qualification and P05 reserved for frozen-rule holdout evaluation. The launcher selects only the named case.

The original capture record documents the independently authored fixtures and their measured results. The checked-in launcher received a static syntax check after its paths were made configurable. [SOLIDWORKS capture entry](../../Changes/Research/SolidWorksPairedCaptures.md)

## Recipe compiler compatibility

Before changing recipe compilation, capture the existing default-case outputs
and compare them after the change. The [comparison guide](../../Changes/Research/Automation/CaptureRecipeCompilationComparison.md)
describes the command, optional assembly and drawing demonstrators, and its limits.

## Queued circular readback

Use the existing installation configuration and a dedicated licensed Windows desktop with SOLIDWORKS build `34.4.1.1011`.
The queued `p02-readback` operation reads the five pinned circular controls with healthy controls and a directly owned native process.
Start its listener with the explicit operation.

```powershell
python -B re/automation/ApplicationWorkers/SolidWorksReadbackWorker.py --installation C:/KitPrivate/Installation.json --readback-operation p02-readback listen --interop 'C:/Program Files/SOLIDWORKS Corp/SOLIDWORKS/SolidWorks.Interop.sldworks.dll'
```

Configure the supervisor runner with the same installation path and `--readback-operation p02-readback` before `dispatch`.
Set the controller job options to its exact `source_revision` and `readback_operation` with value `p02-readback`.
Use the [native testing procedure](../../Tasks/Research/AutomationNativeTesting.md) for the controller store, installation, runner and resource configuration.
The successful artifact roster contains `readback.plan`, `readback.measurements`, `readback.receipt` and `dispatch`.
The receipt requires five observed files and five `circle_bindings_verified` results.

Timeout recovery uses the existing listener flags and supervisor rearm protocol.
The archived rearm verifier checks the P02 operation against the retained job definition.
The listener and dispatcher verify their Windows safety helpers against the installation's configured source revision.
Changed helper bytes fail admission before queued native work.

These observations remain unqualified research evidence.
P02 qualification requires independent evidence admission and the frozen-rule protocol.
See [the A08f change](../../Changes/Research/Workers/SolidWorks/CircularReadbackQueue.md) for process verification and the native build prerequisite.

## Document demonstrators

Run `python re/automation/CaptureTools/Catalogue/SolidWorks/CheckDocumentContract.py`
for an offline check of batch preparation and synthetic observations. It uses
a temporary directory and never starts CAD. Supply a short temporary root on
Windows if the native path limit is exceeded.

The assembly and drawing demonstrators use pre-existing part saves with
matching case identities and receipts. Pass PrerequisiteFiles to RunSolidBatch
on an existing authorized fresh-process lane. Desktop and routine modes are
refused. These demonstrators have no autonomous catalogue assignment.
See [document verification](../../Changes/Research/Workers/SolidWorks/Documents/DocumentVerification.md).

For assembly and drawing prerequisites, use a [verified baseline save](../../Changes/Research/Workers/SolidWorks/Documents/BaselinePrerequisites.md) from the earlier capture. Edited archives share the receipt and are ineligible.

Use [document stage selection](../../Changes/Research/Workers/SolidWorks/Documents/DocumentStages.md) to plan shared prerequisites and resume dependent cases from the same verified capture history.

For the two discovery demonstrators, see [controller submission and resume](../../Changes/Research/Workers/SolidWorks/Documents/DocumentCaptureJobs.md). Schema version 2 schedules shared parts and restores pinned document dependencies without using archived host paths.

## Assembly replay

Discovery requests containing the assembly demonstrator automatically forward
part evidence to the decoder. Inspect component_sha256 and translation_matches
per save alongside unresolved findings. The [two-component replay](../../Changes/Research/Workers/SolidWorks/Documents/CapturedAssemblyLinks.md)
requires accepted fresh reopen measurements and preserves unqualified status.

## Comparing part edits

Inspect edit_differentials in the completed catalogue.decode records for
stable byte ranges and exact numeric matches. A needs_independent_counterexample
result requires more evidence. See [edit comparison and offline replay](../../Changes/Research/Workers/SolidWorks/Documents/EditDifferentials.md).

## Selecting retained challenges

Only discovery part batches collect edit differentials. Inspect edit_contrasts
in CatalogueResult.json for retained exclusions, conflicting evidence and
the next required experiment. [Selection rules](../../Changes/Research/Workers/SolidWorks/Documents/EditContrasts.md)
describe the limits. No selection promotes a decoder rule.

## Existing operation projections

[Sketch support and edit commands](../../Changes/Research/Inference/Capture/SketchSupportAndEditCommands.md)
describes the offline sketch checks and the command diagnostics to inspect after a rejected capture.

[Guided pattern preselection](../../Changes/Research/Workers/SolidWorks/GuidedPatternPreselection.md)
describes seed selection for curve-, sketch-, and table-driven catalogue captures.

[Fillet tangent propagation](../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/FilletTangentPropagation.md) reads the loader-owned switch and prepares guarded contrast controls.

[Adjacent-tangent fillet fixture](../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/AdjacentTangentFilletFixture.md) describes the generated witness for a rebuild that traverses a line?arc?line tangent chain.

The [owned tangent fixture capture procedure](../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/OwnedTangentFilletCapture.md) covers admission, the fixed allowance, and the separately owned author and reopen phases.

The [working tangent fixture bridge](../../Changes/Research/Inference/Offsets/WorkingTangentFixture.md) connects a pinned working-file challenge to that fixture and records the request when capture is held.

The [sharp-exit tangent counterexample](../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/TangentSharpExitChallenge.md) checks whether an established tangent chain stops at a subsequent sharp junction.

The [working tangent switch comparison](../../Changes/Research/Inference/Offsets/WorkingTangentComparison.md) ranks frozen bit candidates against sealed ordinary fillet controls.

The [ordinary tangent dispatch cycle](../../Changes/Research/Inference/Offsets/WorkingTangentDispatch.md) can submit and consume those three requests through the configured capture owner and its fixed allowance.

The [independent tangent qualification handoff](../../Changes/Research/Inference/Offsets/WorkingTangentQualification.md) prepares and checks three fresh saved-switch controls after sealed ordinary discovery.

The [tangent holdout capture cycle](../../Changes/Research/Inference/Offsets/WorkingTangentValidationDispatch.md) can resume those requests through their fixed native owner allowance.

The [qualified working tangent projection](../../Changes/Research/Inference/Offsets/WorkingQualifiedTangent.md) binds the saved switch qualification to each strict single-edge fillet source.

[Boss direction state](../../Changes/Research/Workers/SolidWorks/Extrusions/BossDirectionState.md) reads the native two-direction switch on a typed source owner and preserves the single-direction midplane mode.

[Working start-offset reversal](../../Changes/Research/Inference/Offsets/WorkingOffsetSwitch.md) records the typed start switch alongside the independently saved extrusion direction in a strict working read.

The [crossed-offset dispatch cycle](../../Changes/Research/Inference/Offsets/WorkingOffsetDispatch.md) can submit and consume one admitted reversed-start, forward-extrusion control through the existing capture owner.

The [independent offset qualification handoff](../../Changes/Research/Inference/Offsets/WorkingOffsetQualification.md) prepares and checks three new cases after sealed crossed-offset discovery.

The [offset holdout capture cycle](../../Changes/Research/Inference/Offsets/WorkingOffsetValidationDispatch.md) can submit that frozen roster through a fixed native owner allowance.

The [qualified working offset projection](../../Changes/Research/Inference/Offsets/WorkingQualifiedOffset.md) binds the sealed qualification to each strict source and its typed XY rectangle Boss.

For tied draft angles the discovery worker consults the retained operation
reader. Inspect operation_field and reader_location alongside remaining
candidates in edit_contrasts. [Projection evidence](../../Changes/Research/Workers/SolidWorks/Documents/RetainedEditProjection.md)
covers the already exposed controls only.
For on-demand fresh-process checks of retained document-reopen captures, see
[verify one retained SOLIDWORKS capture edit](../../Changes/Research/Workers/SolidWorks/Verification/DeferredCaptureEdit.md).
## Restore the combined capture guard

The combined operational guard can adopt an existing catalogue launcher through an identity-bound `adopt_process` receipt.
Confirm guard exit before preparing a new deployment.
Verify the launcher's PID, creation time, exact command, configuration hashes, and native descendant ancestry.
Preserve the original launch baseline and refill counters.
Remove stale adoption identities from completed cohorts.
Register only sealed, unstarted successors through the stopped guard's deployment.

Launch through hidden `Invoke-CimMethod Win32_Process Create` with detached startup information.
Verify the guard interpreter separately from the virtual-environment launcher.
Require advancing status timestamps, a live identity-matched adopted launcher, and the expected successor order.
Retain the intervention receipt and original deployment before making changes.

The 2026-12-10 [restoration entry](../../Changes/Research/Workers/SolidWorks/Operations/CaptureGuardRestoration.md) records the exact incident and verification.
Its incident script refuses changed identities and must not serve as a later general restart command.
The deployed procedure lives in `D:/Cg27A/RuntimeGuard/README.Combined.txt`.
The [status-reader gotcha](../../Gotchas/Research/Supervisor/CaptureGuard/StatusReadersCanStopCaptureGuard.md) explains publication contention and recovery.

## Offline API preflight

Run the static scan against the extracted SOLIDWORKS API help and installed
`SolidWorks.Interop.swconst.dll` before assigning native capture:

```powershell
python -B re/automation/CaptureTools/Preflight.py --api-docs C:/KitPrivate/SolidWorksApiHelp --output C:/Temp/Preflight.json
```

Set `KIT_SOLIDWORKS_API_DOCS` to reuse the help directory. Use `--swconst` or
`KIT_SOLIDWORKS_SWCONST` to select the matching installed assembly when more than
one version is present. The scan reflects enum metadata without opening the
application. Exit codes are 0 for no errors, 1 for reported errors, and 2 for
unavailable inputs or a failed scan.

For existing features, use the shared definition editor so the harness checks
the committed values after rebuilding. Preflight recognizes edits through this
helper and verifies that a new definition is passed to `CreateFeature`. Selection
marks and coordinates belong to selection data and require no definition
writeback. See the [writeback change entry](../../Changes/Research/Automation/SolidWorksDefinitionWriteback.md).

Pass `--preflight` to
[RegistryQualification.py](../../../re/automation/InferenceGrid/Authoring/Independent/RegistryQualification.py)
to log the report at owner startup. Pass `--preflight hold` to hold recipes
mapped to builder errors before their next batch charge. The report goes in the
owner output directory. Review example differences as suggestions because API
examples often use different geometry and options.

  The scan rejects literal values outside selected documented domains for arc
  direction, segment count, thin extrusion, boundary and loft types, and sketch
  dimension schemes and placements. It does not evaluate variable expressions.
  Valid body-selection and dimension-index alternatives and arbitrary line and
  arc coordinates do not produce example-difference warnings. See the
  [domain rules and limits](../../Changes/Research/Automation/SolidWorksPreflightLiteralDomains.md).
  The [warning triage inventory](SolidWorksPreflightWarningTriage.md) records the
  baseline groups and the remaining unreviewed calls.

Registry capture records checker exceptions and capture infrastructure failures as
per-case rejections with diagnostic tracebacks. A failure with unconfirmed owned
cleanup still stops the owner. See [checker isolation](../../Changes/Research/Supervisor/Catalogue/Scheduling/RegistryCheckerIsolation.md).

Registry qualification caches results by reader, learning sources, receipts, and
referenced archive bytes; see [result input caching](../../Changes/Research/Supervisor/Catalogue/Scheduling/RegistryResultInputs.md).
### Registry coverage census

Run `python re/automation/CaptureTools/FeatureCoverage.py --api-docs PATH`
to refresh the [part coverage report](../../../re/automation/CaptureTools/FeatureCoverage.md)
from extracted SOLIDWORKS help and interop enum metadata. Use the uncovered
families and API links to identify the next recipe targets. The census counts
configured recipe targets. Native qualification requires separate capture evidence.

Add reviewed scalar insert contracts to
[FeatureInsertRecipes.json](../../../re/automation/CaptureTools/Catalogue/Recipes/FeatureInsertRecipes.json)
when the available seed and selection kinds cover the feature's prerequisites.
A control ties a documented insert argument in metres to a writable definition
property. Run API preflight before authoring to check signatures, enum arguments
and readback properties.

Use the ordered `setup` list for named offset planes, profiles on those planes,
planar or lofted seed surfaces, and shelled block seeds. A marked selection can
target a vertex by model coordinates or a surface body by its creating feature.
Declare the expected solid and surface body counts, with `solid_bodies` defaulting
to one. The owner uses two training and two held-out validation roles for
continuous controls. See the [shared insert family change](../../Changes/Research/Automation/SolidWorksSharedInsertFamilies.md).

For structural replay, retain the native feature tree with each reopened
sketch. See [sketch dimensions](../../Changes/Research/Capture/SolidWorks/SketchDimensions.md)
and the [projection failure](../../Gotchas/Research/Recipes/Readback/SketchProjection.md).
For circular arcs, keep the measured midpoint and length for the
[arc sweep check](../../Changes/Research/Capture/SolidWorks/ArcSweep.md).
See [complementary arcs](../../Gotchas/Research/Recipes/Readback/ComplementaryArcs.md).

## Independent sketch controls

Use [explicit sketch controls](../../Changes/Research/Capture/SolidWorks/SketchControlRouting.md)
for qualification cases that share a feature with a primary recipe.
See [shared feature keys](../../Gotchas/Research/Recipes/Readback/SharedFeatureKeys.md)
before resuming an older campaign.

For assembly and drawing requests, follow the
[document planning procedure](../../Changes/Research/Capture/SolidWorks/DocumentDispatch.md)
and check [document prerequisites](../../Gotchas/Research/Recipes/Readback/DocumentPrerequisites.md).

See [pattern evidence](../../Changes/Research/Capture/SolidWorks/PatternEvidence.md)
for control counts and [pattern credit](../../Gotchas/Research/Recipes/Readback/PatternCredit.md)
for the current relation limitation.

Compare [edit commands and measured bindings](../../Gotchas/Research/Recipes/Readback/MillimetreEditReadback.md)
separately when checking saved edits and restores.

On investigator resume, check [pattern decision reuse](../../Changes/Research/Investigator/PatternDecisionReuse.md)
before relying on retained capability results.

For failed reference curves, inspect [the rebuild evidence](../../Changes/Research/Capture/SolidWorks/CurveRebuildEvidence.md)
before attributing the failure to opening the file.

During handoff, follow [registry stop behavior](../../Changes/Research/Supervisor/Runtime/StopTicketScan.md)
when a historical ticket scan is still running.

Check [pattern circle operands](../../Changes/Research/Capture/SolidWorks/PatternCircleOperands.md)
before interpreting local IDs or comparing owner observations.

For rejected measurements, check [native ticket routing](../../Changes/Research/Supervisor/Runtime/NativeTicketRouting.md)
against the active repair index.
For recurring rejections, check the [request retry limit](../../Changes/Research/Supervisor/Runtime/RepeatedRequestHold.md)
before expecting a new deployment to schedule another capture.
Check the [owner replay requirements](../../Changes/Research/Supervisor/Runtime/OwnerReplayFloor.md)
when the repair queue contains only failure records.
For curve samples and spline derivatives, inspect the
[evaluation status](../../Changes/Research/Supervisor/Runtime/CurveEvaluationStatus.md)
before interpreting geometric values.
For parabola length discrepancies, compare the [native speed samples](../../Changes/Research/Supervisor/Runtime/ParabolaLengthEvidence.md)
with the retained segment measurement before attributing the difference.
For a sweep source mismatch, inspect the [separate segment and curve comparisons](../../Changes/Research/Supervisor/Runtime/SweepIdentityEvidence.md).
For filled squares, relation operand ownership and section failures, see the
[sketch capture checks](../../Changes/Research/Supervisor/Runtime/FilledPatchCapture.md)
and [driven height observation](../../Gotchas/Research/Supervisor/Runtime/DrivenPatchHeight.md).
For the shared sheet-metal builder, check the [blind flange length](../../Changes/Research/Supervisor/Runtime/BlindFlangeLength.md)
and [flange end condition](../../Gotchas/Research/Supervisor/Runtime/FlangeEndCondition.md).
For an edge association error, inspect [typed flange inputs](../../Changes/Research/Supervisor/Runtime/TypedFlangeArrays.md)
and [array marshaling](../../Gotchas/Research/Supervisor/Runtime/FlangeArrayMarshalling.md).
For cross-break evidence, distinguish the [parent roster](../../Changes/Research/Supervisor/Runtime/CrossBreakParentRoster.md)
from [source face identity](../../Gotchas/Research/Supervisor/Runtime/CrossBreakFaceIdentity.md).
For sweep receipts, verify [source agreement](../../Changes/Research/Supervisor/Runtime/SweepSourceAgreement.md)
and check for [selection fallback](../../Gotchas/Research/Supervisor/Runtime/SweepSelectionFallback.md).
Check [parabola intervals](../../Changes/Research/Supervisor/Runtime/ParabolaSegmentInterval.md) against the [underlying domain](../../Gotchas/Research/Supervisor/Runtime/UntrimmedParabolaDomain.md).
For [refreshed tickets](../../Gotchas/Research/Supervisor/Runtime/RefreshedCaptureTickets.md), inspect [pending capture groups](../../Changes/Research/Supervisor/Runtime/PendingCaptureGroups.md).
Verify [pierce definition operands](../../Changes/Research/Supervisor/Runtime/PierceDefinitionOperands.md) alongside the [current points](../../Gotchas/Research/Supervisor/Runtime/PierceCurrentPoints.md).
Check [sketch and sweep evidence](../../Changes/Research/Supervisor/Runtime/SketchAndSweepEvidence.md) for a [shared tangent point](../../Gotchas/Research/Supervisor/Runtime/SharedTangentPoint.md).
Review [recovery evidence](../../Changes/Research/RecoveryEvidence.md) for [missing witnesses and sweep picks](../../Gotchas/Research/RecoveryEvidence.md).
Use [parent contrasts](../../Changes/Research/ParentContrasts.md) to plan creation-order controls from exposed structural captures.
Check the [curve source candidate](../../Changes/Research/CurveSource.md) separately from the remaining parent differences.
[Check origin sketch ownership](../../Changes/Research/OriginBinding.md) before relying on profile ancestry.
Inspect [origin dependencies](../../Changes/Research/SketchOriginDependencies.md) separately from inherited extrusion parents.
Use [relationship discovery](../../Changes/Research/RelationshipDiscovery.md) to prioritize unresolved comparisons by distinct working-file hash.
Inspect [embedded face candidates](../../Changes/Research/FaceSupportProbe.md) within deferred support evidence.
Check the [extrusion face binding](../../Changes/Research/FaceCapBinding.md) before interpreting a face occurrence.
For a [nested simple hole](../../Changes/Research/NestedHoleSupport.md), compare the cut prefix and the sketch child separately.
For terminal offset starts, check [the profile object join](../../Changes/Research/OffsetAncestry.md).
For [thin extrusions](../../Changes/Research/ThinOrigin.md), check the typed object extent and thin specification.
For differing principal planes, inspect [the two datum frames](../../Changes/Research/DatumFrames.md).
Check [deferred sketch supports](../../Changes/Research/OriginPrefix.md) before interpreting partial working-file evidence.
Use the [inventory review](../../Changes/Research/ProjectionInventory.md) to separate empty manager records from unexplained graph differences.
Check the [projection parent regressions](../../Changes/Research/ProjectionRegression.md) on both selection pairs.
Inspect [reader candidates and version scope](../../Changes/Research/ProjectionRuleScope.md) before reserving validation cases.
Check [unresolved curve operations and face contrasts](../../Changes/Research/CurveGapDiscovery.md) even when document copies validate.
Require [sketch and target face measurements](../../Changes/Research/ProjectionOperands.md) when scoring reserved projections.
Compare [curve face array candidates](../../Changes/Research/CurveFaceProbe.md) separately from the provisional source-sketch prefix.
Examine [curve wire identity](../../Changes/Research/CurveWireProbe.md) before attributing additional dependencies.
Check [projected wire geometry](../../Changes/Research/CurveWireFrames.md) for conditional cap comparisons.
Inspect the [inter-frame face alias](../../Changes/Research/CurveFaceAlias.md) separately from the cap match.
[Compare opposite block caps](../../Changes/Research/ProjectionCapContrast.md) when the selected face changes under the same seed.
[Plan a matched line variant](../../Changes/Research/ProjectionSlopePair.md) if a legacy upper cap lacks operand measurements.
[Check prior training reports](../../Changes/Research/ProjectionTrainingHistory.md) before repeating either side.
Inspect [document replay](../../Changes/Research/ProjectionDocumentReplay.md) for each save before attributing a recovered link.
Compare the [working curve replay](../../Changes/Research/WorkingCurveReplay.md) separately from the original strict document.
[Freeze the projection training history](../../Changes/Research/ProjectionHistory.md) before reserving independent designs. Keep the [training checkpoint](../../Changes/Research/ProjectionCheckpoint.md) unchanged through scoring.
Use the [private score publication procedure](../../Changes/Research/ProjectionScorePublication.md) when resuming an interrupted comparison.
Freeze the [capture dependency roster](../../Changes/Research/ProjectionDependencies.md) before private staging.
Use the [single private attempt procedure](../../Changes/Research/ProjectionLaunch.md) for a four-case projection cohort.
Check the [reserved source gate](../../Changes/Research/ProjectionSourceGate.md) before private scoring.
[Compare original inputs after scoring](../../Changes/Research/ProjectionOriginals.md) before reporting a regression result.
[Retain failed cohort exclusions](../../Changes/Research/ProjectionRejections.md) when a completed batch contains a native rejection.
[Check unbundled saves](../../Changes/Research/ProjectionAttemptFiles.md) after a private verification rejection.
[Rescan interrupted private saves](../../Changes/Research/InterruptedProjection.md) after the owner confirms the writer has exited.
[Check the registered build and private batch](../../Changes/Research/ProjectionHost.md) before enabling any resource.
[Exclude completed controls](../../Changes/Research/ProjectionAdviceReuse.md) before requesting a model recommendation. Use [supervised projection advice](../../Changes/Research/SupervisedProjectionAdvice.md) for an approved Windows decision.
[Recheck advice on restart](../../Changes/Research/AdviceRestart.md) before relying on a saved recommendation.

Check the [Windows executable path and tool isolation](../../Gotchas/Research/AdviceExecutable.md) before enabling advice.
[Bind working gaps](../../Changes/Research/WorkingAdvice.md) to limit advice to matching exposed controls.
[Inspect typed relationship candidates](../../Changes/Research/WorkingRelationships.md) when reprocessing working parts. Check [nested plane inputs](../../Changes/Research/NestedPlaneInputs.md) before crediting a support switch.
Check the [direct origin replay](../../Changes/Research/OriginReplay.md) separately before interpreting extrusion ancestry.
