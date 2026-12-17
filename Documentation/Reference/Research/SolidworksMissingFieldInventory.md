# SOLIDWORKS missing-field inventory

This inventory promotes the offline audit at source revision `218701b09e38` with the correction below. It contains 41 classified rows from 22 seed groups and 104 reviewed candidates. Rows include aggregates, refusal classes and overlapping observations: they are not a count of unique physical fields. Scope IDs are affected or illustrative, not exhaustive. C32 and C33 concern Fusion rather than the SOLIDWORKS catalogue. The linked source establishes the observation; kind, scope, stage, priority and cheapest next evidence are triage, not newly measured facts.

Decode means interpretation or owner identification; write means generation or an existing refusal; verify means independent semantic, held-out or native qualification. P0 denotes core semantic, reference, container or generation debt; P1 a bounded qualification gap; P2 narrower presentation, bookkeeping or uncertainty. Write-stage debt is not a claim of current SOLIDWORKS write support. Use the [evidence](../../../re/Playbook/Evidence.md), [corpus correlation](../../../re/Playbook/CorpusCorrelation.md) and [loader analysis](../../../re/Playbook/LoaderAnalysis.md) techniques for the proposed future work.

C66 is dropped: the scanner retains an opaque historical name, but the later build-specific source identifies the word as a feature-reference timestamp. The scanner still lacks class-map qualification, tracked separately as R14. C13 remains open for broader integration, but newer evidence resolves the P05 selected line in a bounded linked graph. See the [timestamp evidence](../../../re/solidworks/records/PrincipalSupportCandidates.md#feature-reference-timestamp), [gotcha](../../Gotchas/Conversion/Solidworks/Readers/TimestampPlaneFallback.md) and [P05 axis boundary](../../../re/solidworks/records/P05TypedRevolveAxisBoundary.md). The [corrected machine-readable audit](../../../re/solidworks/RecipeDrafts20261217/Audits/missing-field-classification-maintained.json) preserves the original candidate IDs; the original draft remains historical.

## Unresolved observations and fields

### R1: moSkDimHandleValG2_c dimension selector

- Kind / priority: identity-reference / P0
- Blocking scopes: `family:configuration:equation`, `family:configuration:dimension-link`, `family:document:persistent-identity`
- Stages: decode, write, verify. Writing requires a valid selector; read impact is inferred.
- Cheapest next evidence: Trace existing handle loader, compare dimension-target-only captures, hold out another target.
- Source: [4. What this does and does not license a writer to do](../../../re/solidworks/records/Equations.md)

### R2: Contents/Config-0 relation insertions and subsequent map indices

- Kind / priority: ownership-container / P0
- Blocking scopes: `family:configuration:equation`, `family:configuration:global-variable`
- Stages: write, verify. Archive-map debt, not one physical field.
- Cheapest next evidence: Trace existing zero/one-relation configuration map; hold out multiple relations.
- Source: [4. What this does and does not license a writer to do](../../../re/solidworks/records/Equations.md)

### R3: Scattered duplicate equation strings and manager-list ownership

- Kind / priority: ownership-container / P1
- Blocking scopes: `family:configuration:equation`, `family:configuration:global-variable`
- Stages: decode, write, verify. Snapshot explanation is a hypothesis.
- Cheapest next evidence: Trace the affected manager and snapshot/list boundaries on existing inputs.
- Source: [5. Unresolved: the scattered duplicates in `Camshaft`](../../../re/solidworks/records/Equations.md)

### R4: Feature-timeline definition and object_data/record_data

- Kind / priority: unknown / P0
- Blocking scopes: `family:document:part-document`, `family:state:feature-order`, `family:state:parent-child-dependencies`
- Stages: decode, write, verify. Grouped cohort debt, not proof every feature family is undecoded.
- Cheapest next evidence: Group existing receipts by actual owner; trace one loader per group against measurements.
- Source: [G1. Feature-definition records (2,886 + 2,775 entries)](../../../re/solidworks/UnresolvedDecodes.md)

### R5: Operation/direction/frame triple

- Kind / priority: parametric input / P0
- Blocking scopes: `family:extrude:boss-base-extrude`, `family:extrude:cut-extrude`
- Stages: decode, write, verify. Cohort-specific independent qualification gap.
- Cheapest next evidence: Join existing operation, reversal and plane controls to owner records, then hold out another plane.
- Source: [G1. Feature-definition records (2,886 + 2,775 entries)](../../../re/solidworks/UnresolvedDecodes.md)

### R6: Native byte accounting and undiscovered native records

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:part-document`, `family:strictdata:unknown-record-retention`
- Stages: verify. Coverage gap, not an identified field.
- Cheapest next evidence: Compare archive-walker coverage with stream directory and receipt paths.
- Source: [Evidence contract](../../../Documentation/Reference/Research/SolidworksResearchReader.md)

### R7: P04 sketch dimension ownership in configuration stream

- Kind / priority: identity-reference / P0
- Blocking scopes: `family:sketchdimensions:linear-dimension`, `family:sketchdimensions:driving-dimension`, `family:document:document-units`
- Stages: decode, write, verify. Excluded from bounded inch check, not all dimension reads.
- Cheapest next evidence: Trace the six P04 dimension owners through the configuration map and existing inch/metric controls.
- Source: [Discovery census](../../../Documentation/Reference/Research/SolidworksResearchReader.md)

### R8: Nonempty configuration-object list and non-null configured-relation pointer

- Kind / priority: ownership-container / P0
- Blocking scopes: `family:configuration:configuration`, `family:configuration:dimension-link`
- Stages: decode, write, verify. Only empty generation-19000 branch is documented.
- Cheapest next evidence: Inspect stream loader and compare empty/one-item and null/non-null controls independently.
- Source: [Empty SOLIDWORKS configuration object streams contain a pointer](../../../Documentation/Gotchas/Conversion/Solidworks/ConfigurationObjectFraming.md)

### R9: ISolidWorksInformation.xml mass value and producer formatting

- Kind / priority: derived cache / P2
- Blocking scopes: `family:configuration:configuration`, `family:strictdata:native-metadata`
- Stages: write, verify. Mass override is not established.
- Cheapest next evidence: Compare existing geometry-only edits with measured mass; inspect producer formatting and hold out another mass.
- Source: [Remaining SOLIDWORKS information metadata](../../../Documentation/Changes/Research/Writers/SolidWorks/Metadata/SolidWorksConfigurationProperties.md)

### R10: Config material uoModelData_c body

- Kind / priority: ownership-container / P1
- Blocking scopes: `family:properties:part-material`, `family:properties:density`
- Stages: decode, write, verify. Equal-density bounded replay does not prove all materials.
- Cheapest next evidence: Trace the model-data loader; compare density-only and assignment-only controls.
- Source: [Replay](../../../re/solidworks/WriterResearch/ConfigMaterial.md)

### R11: Linked/evaluated and typed property values

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:document-properties`, `family:properties:custom-property`, `family:properties:configuration-property`, `family:properties:linked-property`
- Stages: decode, write, verify. Aggregate mixes reference ownership and values.
- Cheapest next evidence: Compare one changed link, value, type or scope per pair; hold out unequal same-name scopes.
- Source: [Then: document state, assemblies and drawings](../../../re/solidworks/CaptureBacklog.md)

### R12: Drawing sheet/view model and associativity

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:drawing-document`, `family:drawing:drawing-sheet`
- Stages: decode, write, verify. Missing route/model, not an identified wire field.
- Cheapest next evidence: Inventory existing drawing evidence, then vary one view attribute in a linked drawing if needed.
- Source: [Inventory and coverage](../../../re/solidworks/LaterPhaseCoverage.md)

### R13: Native multi-configuration selection

- Kind / priority: unknown / P1
- Blocking scopes: `family:configuration:configuration`
- Stages: verify. Verification gap, not a particular missing wire field.
- Cheapest next evidence: Switch between independently authored native configurations with distinct values, save and reopen; hold out another hierarchy.
- Source: [Selecting an already active configuration does not verify switching](../../../Documentation/Gotchas/Conversion/Solidworks/ActiveConfigurationControl.md)

### R14: principal plane candidate class-reference ownership

- Kind / priority: identity-reference / P0
- Blocking scopes: `family:sketch:sketch-support`, `family:document:origin-and-primary-planes`
- Stages: decode, write, verify. Scanner candidates lack class-map ownership.
- Cheapest next evidence: Walk inherited archive class maps for existing candidate spans; correlate a measured support change.
- Source: [Implementation and unresolved proof](../../../re/solidworks/records/PrincipalSupportCandidates.md)

### R15: selected representation and visual-state attribute scalar policy

- Kind / priority: display-only / P2
- Blocking scopes: `family:appearance:appearance`, `family:appearance:display-mode`
- Stages: write, verify. Presentation intent inferred; scalar policy and allocation chronology unknown.
- Cheapest next evidence: Inspect existing visual-state allocator; vary selected representation alone and hold out another appearance.
- Source: [Component owner and reference fields](../../../re/solidworks/WriterResearch/VisualStateWire.md)

### R16: company or user slot outside measured owner table

- Kind / priority: identity-reference / P2
- Blocking scopes: `family:strictdata:save-history`, `family:strictdata:native-metadata`
- Stages: decode, write, verify. Out-of-roster case only; no actual unmatched actor asserted.
- Cheapest next evidence: Walk the typed roster on a multi-user save; compare a separate actor edit and reopen.
- Source: [Native saves can add a revision user](../../../Documentation/Gotchas/Conversion/Solidworks/Archive/Properties/RevisionUsersCanAccumulate.md)

### R17: manager, empty property-owner, visual-state, history and Definition fields

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:part-document`, `family:document:document-properties`, `family:appearance:appearance`, `family:strictdata:save-history`
- Stages: decode, write, verify. Composite source-preservation gap for three archives; overlaps other rows.
- Cheapest next evidence: Use source residual inventory to isolate one owner at a time; reuse the cited native measurements.
- Source: [Verify combined SOLIDWORKS sketch and presentation](../../../Documentation/Changes/Research/Solidworks/SolidworksNativeCompositionVerification.md)

### R18: declared pattern-count native byte location

- Kind / priority: parametric input / P1
- Blocking scopes: `family:pattern:linear-pattern`, `family:sketchpattern:linear-sketch-pattern`
- Stages: decode, verify. Representative scope IDs only; exact pattern family unspecified.
- Cheapest next evidence: Compare existing count-only pattern saves against typed declarations; hold out another count.
- Source: [SOLIDWORKS dimension provenance](../../../Documentation/Changes/Research/Inference/SolidWorksDimensionProvenance.md)

### R19: missing or ambiguous equation references and targets

- Kind / priority: identity-reference / P0
- Blocking scopes: `family:configuration:equation`, `family:configuration:dimension-link`, `family:sketchdimensions:linked-dimension`
- Stages: decode, write, verify. Public writes/conversions refuse affected unresolved inputs, not all equations.
- Cheapest next evidence: Inspect affected equation and parameter-owner graph; compare target-only changes and hold out duplicate names.
- Source: [SOLIDWORKS dimension references in equations](../../../Documentation/Changes/Research/SolidWorksEquationBindings.md)

### R20: native-only feature-timeline definitions: document/folder, sketch references, datums, lights, origins, user operations and sheet-metal contexts

- Kind / priority: unknown / P0
- Blocking scopes: `family:document:part-document`, `family:state:feature-order`, `family:state:parent-child-dependencies`
- Stages: decode, write, verify. 2,449 observations are not 2,449 feature families; overlaps R4.
- Cheapest next evidence: Group existing ledger pointers by owner and trace representative loaders against controls.
- Source: [SOLIDWORKS priorities](../../../Documentation/Reference/Research/OfflinePartSemanticBacklog.md)

### R21: four ambiguously bound inch dimensions; native-name and legacy-property-layout diagnostics

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:document-units`, `family:document:document-properties`, `family:sketchdimensions:linear-dimension`
- Stages: decode, write, verify. Composite item contains distinct classes.
- Cheapest next evidence: Reconcile inch owners and roles; inspect legacy-property and native-name diagnostics separately.
- Source: [SOLIDWORKS priorities](../../../Documentation/Reference/Research/OfflinePartSemanticBacklog.md)

### R22: retained-byte semantic observations

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:part-document`, `family:strictdata:unknown-record-retention`
- Stages: decode, write, verify. 12,010 overlapping observations are not unique bytes or fields; overlaps R4 and R20.
- Cheapest next evidence: Cluster receipt pointers by owner and use loader paths and controls to distinguish input, cache and bookkeeping.
- Source: [SOLIDWORKS priorities](../../../Documentation/Reference/Research/OfflinePartSemanticBacklog.md)

### C2: Independent varying diameter copy

- Kind / priority: unknown / P1
- Blocking scopes: `family:sketchconics:circle`, `family:sketchdimensions:diameter-dimension`
- Stages: decode, write, verify. Not either identified returned cache; purpose is unknown.
- Cheapest next evidence: Inspect display loader and existing diameter-only sweep; hold out a diameter and unrelated geometry change.
- Source: [P02: CircleSketch, Contents/Config-0-ResolvedFeatures](../../../re/solidworks/SketchDimensionByteMap.md)

### C4: Annular Boss five end-property words

- Kind / priority: unknown / P0
- Blocking scopes: `family:extrude:boss-base-extrude`, `family:extrude:surface-extrude`
- Stages: decode, write, verify. Names known, source values and generation policy unresolved; not all proven inputs.
- Cheapest next evidence: Compare unchanged rebuild/save, depth-only and one cap/surface setting with typed reader and topology evidence.
- Source: [Signed end properties](../../../re/solidworks/WriterResearch/AnnularBoss/BossBase.md)

### C7: Empty display view-tag archive-condition selection

- Kind / priority: unknown / P2
- Blocking scopes: `family:sketchdimensions:linear-dimension`, `family:strictdata:annotation-layout`
- Stages: write, verify. Identical null outputs do not distinguish branches; drawing impact is hypothetical.
- Cheapest next evidence: Inspect display-handle condition; compare populated versus absent view references.
- Source: [Reference fields and dimension ownership](../../../re/solidworks/WriterResearch/DisplayHandle.md)

### C13: Revolve axis intra-sketch entity reference

- Kind / priority: identity-reference / P1
- Blocking scopes: `family:revolve:boss-base-revolve`, `family:sketchlines:centerline`
- Stages: decode, write, verify. P05's selected line resolves in a bounded linked graph; aggregate owner and production integration remain open.
- Cheapest next evidence: Compare independently authored axis-only retargets with a decoy line, freeze the rule and hold out P05 as proposed in the source.
- Source: [P05 typed revolve axis and direction boundary](../../../re/solidworks/records/P05TypedRevolveAxisBoundary.md)

### C19: Origin ProfileState semantic role

- Kind / priority: unknown / P2
- Blocking scopes: `family:document:origin-and-primary-planes`, `family:strictdata:native-metadata`
- Stages: decode, write, verify. Location and width known, effect unclassified.
- Cheapest next evidence: Trace Origin loader; compare repeated no-op saves and one profile-state edit.
- Source: [P03 datum and Origin record differences](../../../re/solidworks/records/P03DatumRecordOwnership.md)

### C29: Legacy versus modern property-manager layout and owner

- Kind / priority: version-envelope / P1
- Blocking scopes: `family:document:document-properties`, `family:properties:custom-property`
- Stages: decode, write, verify. Do not remove unknown property state or infer all modern property handling fails.
- Cheapest next evidence: Compare existing legacy and generation-19000 property graphs and directory owners; add literal-property-only contrast if needed.
- Source: [Base reader and independent controls](../../../re/solidworks/records/VendorBlindBossSourceAdmission.md)

### C32: Fusion saved material aliases, textures and mappings

- Kind / priority: unknown / P2
- Blocking scopes: none in the SOLIDWORKS catalogue
- Stages: decode, write, verify. Outside SOLIDWORKS catalogue; Fusion implementation not independently checked.
- Cheapest next evidence: Inspect Fusion saved-material loader; vary one alias, texture or mapping per pair and hold out another material.
- Source: [A05 integration and semantic qualification](../../../Documentation/Reference/Research/AutomationSteps.md)

### C33: Fusion signed-depth driving-copy ownership

- Kind / priority: parametric input / P1
- Blocking scopes: none in the SOLIDWORKS catalogue
- Stages: decode, write, verify. Outside SOLIDWORKS catalogue; two matching locations do not establish rebuild driver.
- Cheapest next evidence: Trace Fusion depth loader on paired saves; change depth only and reopen/rebuild with another signed value as holdout.
- Source: [Reconciled remote evidence and current limits](../../../Documentation/Reference/Research/AutomationSteps.md)

### C52: Historical neutral control Sketch1 selection target

- Kind / priority: identity-reference / P1
- Blocking scopes: `family:sketch:sketch-support`, `family:document:persistent-identity`
- Stages: decode, verify. Specific dangling-reference example, not proof of general native-format defect.
- Cheapest next evidence: Inspect source-bound selection resolution, compare a separately retargeted sketch.
- Source: [Actual behavior](../../../Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md)

### C62: N_Axis selection on renumbered rectangle sketch

- Kind / priority: identity-reference / P1
- Blocking scopes: `family:sketch:planar-sketch`, `family:document:persistent-identity`
- Stages: decode, write, verify. Readback reports differences; names do not prove a renumbering rule.
- Cheapest next evidence: Compare exact-reader identity maps and trace selector; hold out a separately renumbered sketch.
- Source: [Verification](../../../Documentation/Changes/Research/Encoder/ConstrainedBoss/ConstrainedBossSdkReadback.md)

### C75: Unresolved sketch geometry

- Kind / priority: unknown / P0
- Blocking scopes: `family:sketch:planar-sketch`
- Stages: decode, write, verify. Aggregate refusal class, not one field; affected inputs only.
- Cheapest next evidence: Inspect a retained geometry record and control, trace its loader, hold out another shape.
- Source: [Native field write refusal](../../../Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md)

### C75b: Unresolved constraint operand bindings

- Kind / priority: identity-reference / P0
- Blocking scopes: `family:sketch:planar-sketch`, `family:sketchrelations:coincident-relation`
- Stages: decode, write, verify. Illustrative scope; source describes a general refusal class.
- Cheapest next evidence: Trace ordered operand owners in existing empty-reference cases; hold out another relation.
- Source: [Native field write refusal](../../../Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md)

### C75c: Unresolved extrusion termination values

- Kind / priority: parametric input / P0
- Blocking scopes: `family:extrude:boss-base-extrude`, `family:extrude:cut-extrude`
- Stages: decode, write, verify. Do not infer numeric mapping; affected inputs only.
- Cheapest next evidence: Separate native None from numeric termination codes in existing receipts; inspect loader and compare one end condition.
- Source: [Native field write refusal](../../../Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md)

### C78: Offset-plane support-parameter owner link

- Kind / priority: identity-reference / P0
- Blocking scopes: `family:planes:offset-plane`, `family:sketch:sketch-support`
- Stages: decode, write, verify. Identified wrapper/display members do not complete the graph.
- Cheapest next evidence: Continue existing partial source graph and correlate 15-to-18-to-15 offset edit; hold out another plane.
- Source: [SOLIDWORKS offset-plane source ownership inspection](../../../Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksOffsetPlaneOwnershipInspection.md)

### C96: Blind-depth enclosing display unresolved fields

- Kind / priority: unknown / P2
- Blocking scopes: `family:extrude:boss-base-extrude`, `family:strictdata:annotation-layout`
- Stages: write, verify. Fields not individually identified; overlaps C7.
- Cheapest next evidence: Use display loader and depth-only controls to enumerate members before a single-field sweep.
- Source: [SOLIDWORKS writer research for a rectangular blind boss](../../../Documentation/Changes/Research/Writers/SolidWorksWriterResearch.md)

### C100: Thin-extrusion ancillary field meanings

- Kind / priority: unknown / P1
- Blocking scopes: `family:extrude:thin-extrude`
- Stages: decode, write, verify. Mode 3, cap ends and bends are unsupported domains, not proven individual missing fields.
- Cheapest next evidence: Inspect thin-intent packet and ancillary loader; vary one option or D6 edit and hold out another profile.
- Source: [Inspect source-owned SOLIDWORKS thin extrusion intent](../../../Documentation/Changes/Solidworks/Inspection/Parts/SolidworksBoundThinIntent.md)

### C103: Standalone rectangle partition delta byte

- Kind / priority: unknown / P2
- Blocking scopes: `family:sketch:planar-sketch`, `family:strictdata:unknown-record-retention`
- Stages: decode, write, verify. Delta uninterpreted; bounded zero-body projection does not qualify partition state.
- Cheapest next evidence: Compare repeated-save and dimension-edit cases and trace partition loader; use a no-op save if needed.
- Source: [Standalone SOLIDWORKS rectangle body roster](../../../Documentation/Changes/Solidworks/Inspection/Parts/SolidworksStandaloneRectangleRoster.md)

### C62b: Unsupported simple-surface identity representation schema

- Kind / priority: unknown / P1
- Blocking scopes: `family:document:part-document`
- Stages: decode, write, verify. Both readbacks report an unsupported schema; exact semantics and wider applicability remain unverified.
- Cheapest next evidence: Inspect the typed representation class registry and loader for the existing affected source and candidate; compare an independent surface-owner control.
- Source: [Verification](../../../Documentation/Changes/Research/Encoder/ConstrainedBoss/ConstrainedBossSdkReadback.md)

### C65b: Unbound angular dimension native value and unit

- Kind / priority: parametric input / P1
- Blocking scopes: `family:document:part-document`
- Stages: decode, write, verify. An unbound angle retains display degrees without a native value/unit; the exact angle family is not identified.
- Cheapest next evidence: Trace the angular display and driving-parameter owners in an existing affected input; compare an angle-only edit and hold out another angle.
- Source: [SOLIDWORKS dimension provenance](../../../Documentation/Changes/Research/Inference/SolidWorksDimensionProvenance.md)


## Dropped candidates

These 67 candidates did not identify a distinct unresolved field in the cited context, or later evidence resolved the claimed field. Reasons and source links preserve the audit trail.
| Candidate | Reason | Source |
| --- | --- | --- |
| C1 | Broad feature-family grammar, not a field. | [Production support and decoded families](../../../re/solidworks/DecodedPromotion20261127/Inventory.md) |
| C3 | Cohort-wide receipt pattern, aggregate R4/R20. | [Groups by feature family](../../../re/solidworks/UnresolvedDecodes.md) |
| C9 | Generic refusal controls, no identified unknown field. | [Saved Front straight-line Boss resolved feature writing](../../../re/solidworks/WriterResearch/SavedLineBoss/SavedLineResolved.md) |
| C11 | Confidence vocabulary, not a field. | [`Contents/Config-0-ResolvedFeatures` — serialization grammar](../../../re/solidworks/archive/Grammar.md) |
| C12 | Product coverage limits, no named field. | [Candidates and limits](../../../re/solidworks/container/OpenSourceCodec.md) |
| C14 | Superseded historical byte accounting. | [7. Historical byte accounting, before and after (superseded)](../../../re/solidworks/records/ConfigZero.md) |
| C15 | Guard against unknown owners, not a demonstrated unknown in empty controls. | [Source to JSON to generated substreams](../../../re/solidworks/records/EmptyCutPropertyOwner.md) |
| C16 | Bounded trace says no opaque spans. | [Top plane stepped pin revolution](../../../re/solidworks/records/FeatureCorpus.md) |
| C17 | Generic refusal of unspecified polymorphic index. | [A concrete slot name binds an external class by identity](../../../re/solidworks/records/LayoutSchema.md) |
| C18 | Payload/support refusals without individual field. | [Reproduction](../../../re/solidworks/records/LiteralPartTextReaderSlice2026.md) |
| C21 | Explicitly resolved ownership boundary. | [Layout observations](../../../re/solidworks/records/PrincipalSupportCandidates.md) |
| C24 | Says invariant census is not opaque payload. | [`Contents/Config-0-ResolvedFeatures` — segmentation, header semantics, and the field-program debt](../../../re/solidworks/records/Resolvedfeatures.md) |
| C25 | Traced rectangle has no unknown block. | [`Contents/Config-0-ResolvedFeatures` — segmentation, header semantics, and the field-program debt](../../../re/solidworks/records/Resolvedfeatures.md) |
| C26 | Historical opaque classification explained by ownership evidence. | [2. `moCompRefPlane_c` run 1 — a conditional basis block, not an opaque run](../../../re/solidworks/records/Resolvedfeatures.md) |
| C27 | Invariant statistic is not opaque run; unnamed scalars not identified. | [6.2 What the invariant statistic means](../../../re/solidworks/records/Resolvedfeatures.md) |
| C28 | Defines unresolved status, not field. | [Per-class field layouts of `Contents/Config-0-ResolvedFeatures`, recovered from the code](../../../re/solidworks/records/Serialize.md) |
| C30 | Aggregate comparison without field identity. | [Base reader and independent controls](../../../re/solidworks/records/VendorBlindBossSourceAdmission.md) |
| C31 | Fusion ledger reference only. | [Existing assets and revision boundaries](../../../Documentation/Reference/Research/AutomationPlan.md) |
| C34 | Receipt requirements, not native field. | [Artifact design](../../../Documentation/Reference/Research/NeutralContractAudit.md) |
| C35 | Ledger pointer without specific field. | [Scope and evidence](../../../Documentation/Reference/Research/OfflinePartSemanticBacklog.md) |
| C36 | Evidence limitation, not field. | [Scope and evidence](../../../Documentation/Reference/Research/OfflinePartSemanticBacklog.md) |
| C37 | Replay outcome, not field. | [Scope and evidence](../../../Documentation/Reference/Research/OfflinePartSemanticBacklog.md) |
| C38 | Generic instruction to retain entries. | [Procedure](../../../Documentation/Reference/Research/SolidworksResearchReader.md) |
| C42 | Inherited-slot error is misuse, not missing field. | [Configuration unit tables inherit class slots](../../../Documentation/Gotchas/Conversion/Solidworks/Archive/Configuration/UnitTablesInheritClassSlots.md) |
| C44 | CLI qualification policy, no named field. | [Cold part qualification differs from generic portable qualification](../../../Documentation/Gotchas/Conversion/Solidworks/ColdReadCliGuardDelegation.md) |
| C45 | Generic fallback for unrecognized origin. | [Expectation](../../../Documentation/Gotchas/Conversion/Solidworks/Readers/OriginOwnerPoseFallback.md) |
| C46 | Historical parser exception, not field. | [Actual behavior](../../../Documentation/Gotchas/Conversion/Solidworks/Readers/OriginOwnerPoseFallback.md) |
| C47 | Pose-mismatch fallback, not specific field. | [Required handling](../../../Documentation/Gotchas/Conversion/Solidworks/Readers/OriginOwnerPoseFallback.md) |
| C48 | Test expectation, not actual missing field. | [Expectation](../../../Documentation/Gotchas/Conversion/Solidworks/Readers/PrincipalSupportRefusalOrder.md) |
| C49 | Projection preconditions and generic guard. | [Workaround](../../../Documentation/Gotchas/Conversion/Solidworks/Readers/StandaloneSketchBodyRosterIsNotPartitionFingerprint.md) |
| C50 | Generic preservation guidance, no particular field. | [Workaround](../../../Documentation/Gotchas/Conversion/Solidworks/Readers/StandaloneSketchBodyRosterIsNotPartitionFingerprint.md) |
| C51 | Comparison-status warning. | [Expectation](../../../Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md) |
| C54 | Comparison guidance; C52 captures example. | [Workaround](../../../Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md) |
| C55 | Mixed-version comparator workaround, not native field. | [Reader JSON belongs to its SDK revision](../../../Documentation/Gotchas/Research/Readers/ConstrainedBoss/PinnedReaderJsonSchema.md) |
| C56 | Automation setter failure before saving. | [Redundant draft face-array setter faults before saving](../../../Documentation/Gotchas/Research/Workers/SolidWorks/Draft/DraftFaceArraySetterFault.md) |
| C57 | Worker environment hypothesis, not native field. | [Native profile inside a supervised worker](../../../Documentation/Gotchas/Research/Workers/SolidWorks/OwnedNativeAttachment.md) |
| C58 | Scoreboard summary description. | [Behaviour](../../../Documentation/Changes/Research/Automation/ReadScoreboard.md) |
| C59 | Unresolved decode outcomes without field location. | [Independent scale rollback source identity](../../../Documentation/Changes/Research/Builders/ScaleRollbackSourceIdentity.md) |
| C60 | Replay inventory outcome, no named field. | [Progress and verification](../../../Documentation/Changes/Research/Decoding/MergedDecoderReplay.md) |
| C63 | Input-identification hypothesis, not specific field. | [Identify a research input by content](../../../Documentation/Changes/Research/Inference/IdentifyResearchInput.md) |
| C64 | Generic paired-change methodology warning. | [Comparing scalar records across a controlled edit](../../../Documentation/Changes/Research/Inference/PairedScalarChanges.md) |
| C66 | Later build-specific loader evidence identifies the scanner tag as the feature-reference su_CTime; scanner class-map qualification remains separately open as R14. | [Feature reference timestamp](../../../re/solidworks/records/PrincipalSupportCandidates.md) |
| C70 | Comparison error precedence. | [Verification](../../../Documentation/Changes/Research/Readers/Comparison/BulkDecodedComparison.md) |
| C71 | Aggregate outcome; specific N_Axis is C62. | [Verification](../../../Documentation/Changes/Research/Readers/Comparison/ConstrainedBossDirectionOwner.md) |
| C72 | Generic retained definitions, aggregate R4. | [Source-derived positive XY Fusion Boss candidates](../../../Documentation/Changes/Research/Readers/Comparison/FusionSourceBossProbe.md) |
| C73 | Artifact qualification boundary, not field. | [Retained artifacts and qualification](../../../Documentation/Changes/Research/Readers/Comparison/NeutralReaderWorker.md) |
| C74 | Aggregate comparison outcome. | [First-body research compatibility](../../../Documentation/Changes/Research/Readers/Comparison/Ownership/FirstBodyResearchCompatibility.md) |
| C76 | Guard policy, not named field. | [Native field write refusal](../../../Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md) |
| C79 | Broad corpus retains records without naming a field. | [Verification](../../../Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksSymmetricAndOffsetIntent.md) |
| C80 | Unknown combinations outside proof, not a demonstrated missing field. | [SOLIDWORKS two-direction extrusion owners](../../../Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksTwoDirectionExtentOwners.md) |
| C81 | Radial owner/slot resolved later in Circular profile return for same cohort; remaining graph nonspecific. | [SOLIDWORKS radial boss discovery readback](../../../Documentation/Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md) |
| C82 | Remaining boss graph is broad qualification boundary. | [Circular profile return](../../../Documentation/Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md) |
| C83 | Fallback guard for inconsistent joins. | [Packaged circular boss readback](../../../Documentation/Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md) |
| C84 | Conditional diagnostic on failed join. | [Read both bodies and the saved Cut policy in SOLIDWORKS](../../../Documentation/Changes/Research/Readers/SolidWorks/SolidWorksScopedNeutral.md) |
| C85 | Says fields preserved without naming them. | [SOLIDWORKS annular design candidate](../../../Documentation/Changes/Research/Readers/SolidWorks/SolidworksAnnularDesignCandidate.md) |
| C88 | Receipt count only. | [Source and execution](../../../Documentation/Changes/Research/Solidworks/BlindBossDecodeAudit.md) |
| C89 | Aggregate geometry/properties/body ownership without field identity. | [Verification and limits](../../../Documentation/Changes/Research/Solidworks/SolidworksNativeBossComparison.md) |
| C91 | Hypothesis lacks holdout, not field. | [Observe a live pilot inference on two-pad mass data](../../../Documentation/Changes/Research/Supervisor/TwoPadCentroidPilot.md) |
| C92 | Full comparison open without particular field. | [Collect native origin and empty direction references](../../../Documentation/Changes/Research/Verification/NativeReferenceContracts.md) |
| C93 | Formerly unknown counters are identified. | [SOLIDWORKS ghost World and attribute rows](../../../Documentation/Changes/Research/Writers/Partition/SolidWorksGhostWorldRows.md) |
| C94 | Support guard, not a specific unknown beyond R14. | [SOLIDWORKS portable boss support qualification](../../../Documentation/Changes/Research/Writers/SolidWorks/Boss/SolidWorksPortableBossSupport.md) |
| C95 | Negative guard controls. | [SOLIDWORKS portable boss support qualification](../../../Documentation/Changes/Research/Writers/SolidWorks/Boss/SolidWorksPortableBossSupport.md) |
| C97 | Generic unknown-class refusal. | [SOLIDWORKS populated ghost configuration reads](../../../Documentation/Changes/Solidworks/Archive/Configuration/SolidworksPopulatedGhostRead.md) |
| C98 | Controls include unknown ownership, not an actual missing field. | [SOLIDWORKS populated ghost configuration reads](../../../Documentation/Changes/Solidworks/Archive/Configuration/SolidworksPopulatedGhostRead.md) |
| C99 | Class-slot validation and bounded admission, not demonstrated missing field. | [SOLIDWORKS configuration unit tables](../../../Documentation/Changes/Solidworks/Archive/SolidworksConfigUnitTables.md) |
| C101 | Comparison differences without field identity. | [SOLIDWORKS Origin support owner](../../../Documentation/Changes/Solidworks/Inspection/Parts/SolidworksOriginSupportOwner.md) |
| C102 | Contradictory mutation rejection order. | [Verification](../../../Documentation/Changes/Solidworks/Inspection/Parts/SolidworksPlanePlacement.md) |
