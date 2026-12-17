# Missing-field classification

Pinned revision: 218701b09e38ac8832d59273a0183dc17b3a5c55; catalogue SHA-256: 4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1.

Offline source audit only: no live CAD, fresh captures, independent loader sessions, replay or native acceptance. Kinds, priorities, stages and scope impacts are reasoned triage unless a cited source explicitly establishes them. Scope IDs are affected or illustrative, not complete coverage. Seed aggregates overlap and are not unique fields. C32 and C33 concern Fusion and have no applicable SOLIDWORKS catalogue ID. Historical bounded findings must not be generalized to every later branch. Proposed cheapest evidence is future work.

Reviewed 22 seeds and all 104 candidates: 38 candidate mentions confirmed and 66 dropped. 42 rows include overlapping aggregates, grouped mentions and split refusal classes; they are not unique physical fields.

P0 is core semantic/identity/generation debt; P1 a bounded semantic or qualification gap; P2 presentation/bookkeeping or narrower uncertainty. See qualifications. Methods: re/Playbook/CorpusCorrelation.md, re/Playbook/LoaderAnalysis.md and re/Playbook/Evidence.md. Proposed controls are future work.

## Classifications

### R1: moSkDimHandleValG2_c dimension selector

- Kind / priority: identity-reference / P0
- Impact: family:configuration:equation, family:configuration:dimension-link, family:document:persistent-identity; decode, write, verify. Writing requires a valid selector; read impact is inferred.
- Cheapest next evidence: Trace existing handle loader, compare dimension-target-only captures, hold out another target.
- Source: re/solidworks/records/Equations.md § 4. What this does and does not license a writer to do

### R2: Contents/Config-0 relation insertions and subsequent map indices

- Kind / priority: ownership-container / P0
- Impact: family:configuration:equation, family:configuration:global-variable; write, verify. Archive-map debt, not one physical field.
- Cheapest next evidence: Trace existing zero/one-relation configuration map; hold out multiple relations.
- Source: re/solidworks/records/Equations.md § 4. What this does and does not license a writer to do

### R3: Scattered duplicate equation strings and manager-list ownership

- Kind / priority: ownership-container / P1
- Impact: family:configuration:equation, family:configuration:global-variable; decode, write, verify. Snapshot explanation is a hypothesis.
- Cheapest next evidence: Trace the affected manager and snapshot/list boundaries on existing inputs.
- Source: re/solidworks/records/Equations.md § 5. Unresolved: the scattered duplicates in `Camshaft`

### R4: Feature-timeline definition and object_data/record_data

- Kind / priority: unknown / P0
- Impact: family:document:part-document, family:state:feature-order, family:state:parent-child-dependencies; decode, write, verify. Grouped cohort debt, not proof every feature family is undecoded.
- Cheapest next evidence: Group existing receipts by actual owner; trace one loader per group against measurements.
- Source: re/solidworks/UnresolvedDecodes.md § G1. Feature-definition records (2,886 + 2,775 entries)

### R5: Operation/direction/frame triple

- Kind / priority: parametric input / P0
- Impact: family:extrude:boss-base-extrude, family:extrude:cut-extrude; decode, write, verify. Cohort-specific independent qualification gap.
- Cheapest next evidence: Join existing operation, reversal and plane controls to owner records, then hold out another plane.
- Source: re/solidworks/UnresolvedDecodes.md § G1. Feature-definition records (2,886 + 2,775 entries)

### R6: Native byte accounting and undiscovered native records

- Kind / priority: unknown / P1
- Impact: family:document:part-document, family:strictdata:unknown-record-retention; verify. Coverage gap, not an identified field.
- Cheapest next evidence: Compare archive-walker coverage with stream directory and receipt paths.
- Source: Documentation/Reference/Research/SolidworksResearchReader.md § Evidence contract

### R7: P04 sketch dimension ownership in configuration stream

- Kind / priority: identity-reference / P0
- Impact: family:sketchdimensions:linear-dimension, family:sketchdimensions:driving-dimension, family:document:document-units; decode, write, verify. Excluded from bounded inch check, not all dimension reads.
- Cheapest next evidence: Trace the six P04 dimension owners through the configuration map and existing inch/metric controls.
- Source: Documentation/Reference/Research/SolidworksResearchReader.md § Discovery census; candidate mentions: C40

### R8: Nonempty configuration-object list and non-null configured-relation pointer

- Kind / priority: ownership-container / P0
- Impact: family:configuration:configuration, family:configuration:dimension-link; decode, write, verify. Only empty generation-19000 branch is documented.
- Cheapest next evidence: Inspect stream loader and compare empty/one-item and null/non-null controls independently.
- Source: Documentation/Gotchas/Conversion/Solidworks/ConfigurationObjectFraming.md § Empty SOLIDWORKS configuration object streams contain a pointer

### R9: ISolidWorksInformation.xml mass value and producer formatting

- Kind / priority: derived cache / P2
- Impact: family:configuration:configuration, family:strictdata:native-metadata; write, verify. Mass override is not established.
- Cheapest next evidence: Compare existing geometry-only edits with measured mass; inspect producer formatting and hold out another mass.
- Source: Documentation/Changes/Research/Writers/SolidWorks/Metadata/SolidWorksConfigurationProperties.md § Remaining SOLIDWORKS information metadata

### R10: Config material uoModelData_c body

- Kind / priority: ownership-container / P1
- Impact: family:properties:part-material, family:properties:density; decode, write, verify. Equal-density bounded replay does not prove all materials.
- Cheapest next evidence: Trace the model-data loader; compare density-only and assignment-only controls.
- Source: re/solidworks/WriterResearch/ConfigMaterial.md § Replay

### R11: Linked/evaluated and typed property values

- Kind / priority: unknown / P1
- Impact: family:document:document-properties, family:properties:custom-property, family:properties:configuration-property, family:properties:linked-property; decode, write, verify. Aggregate mixes reference ownership and values.
- Cheapest next evidence: Compare one changed link, value, type or scope per pair; hold out unequal same-name scopes.
- Source: re/solidworks/CaptureBacklog.md § Then: document state, assemblies and drawings

### R12: Drawing sheet/view model and associativity

- Kind / priority: unknown / P1
- Impact: family:document:drawing-document, family:drawing:drawing-sheet; decode, write, verify. Missing route/model, not an identified wire field.
- Cheapest next evidence: Inventory existing drawing evidence, then vary one view attribute in a linked drawing if needed.
- Source: re/solidworks/LaterPhaseCoverage.md § Inventory and coverage

### R13: Native multi-configuration selection

- Kind / priority: unknown / P1
- Impact: family:configuration:configuration; verify. Verification gap, not a particular missing wire field.
- Cheapest next evidence: Switch between independently authored native configurations with distinct values, save and reopen; hold out another hierarchy.
- Source: Documentation/Gotchas/Conversion/Solidworks/ActiveConfigurationControl.md § Selecting an already active configuration does not verify switching

### R14: principal plane candidate class-reference ownership

- Kind / priority: identity-reference / P0
- Impact: family:sketch:sketch-support, family:document:origin-and-primary-planes; decode, write, verify. Scanner candidates lack class-map ownership.
- Cheapest next evidence: Walk inherited archive class maps for existing candidate spans; correlate a measured support change.
- Source: re/solidworks/records/PrincipalSupportCandidates.md § Implementation and unresolved proof; candidate mentions: C22, C23

### R15: selected representation and visual-state attribute scalar policy

- Kind / priority: display-only / P2
- Impact: family:appearance:appearance, family:appearance:display-mode; write, verify. Presentation intent inferred; scalar policy and allocation chronology unknown.
- Cheapest next evidence: Inspect existing visual-state allocator; vary selected representation alone and hold out another appearance.
- Source: re/solidworks/WriterResearch/VisualStateWire.md § Component owner and reference fields; candidate mentions: C10

### R16: company or user slot outside measured owner table

- Kind / priority: identity-reference / P2
- Impact: family:strictdata:save-history, family:strictdata:native-metadata; decode, write, verify. Out-of-roster case only; no actual unmatched actor asserted.
- Cheapest next evidence: Walk the typed roster on a multi-user save; compare a separate actor edit and reopen.
- Source: Documentation/Gotchas/Conversion/Solidworks/Archive/Properties/RevisionUsersCanAccumulate.md § Native saves can add a revision user; candidate mentions: C43

### R17: manager, empty property-owner, visual-state, history and Definition fields

- Kind / priority: unknown / P1
- Impact: family:document:part-document, family:document:document-properties, family:appearance:appearance, family:strictdata:save-history; decode, write, verify. Composite source-preservation gap for three archives; overlaps other rows.
- Cheapest next evidence: Use source residual inventory to isolate one owner at a time; reuse the cited native measurements.
- Source: Documentation/Changes/Research/Solidworks/SolidworksNativeCompositionVerification.md § Verify combined SOLIDWORKS sketch and presentation; candidate mentions: C90

### R18: declared pattern-count native byte location

- Kind / priority: parametric input / P1
- Impact: family:pattern:linear-pattern, family:sketchpattern:linear-sketch-pattern; decode, verify. Representative scope IDs only; exact pattern family unspecified.
- Cheapest next evidence: Compare existing count-only pattern saves against typed declarations; hold out another count.
- Source: Documentation/Changes/Research/Inference/SolidWorksDimensionProvenance.md § SOLIDWORKS dimension provenance; candidate mentions: C65

### R19: missing or ambiguous equation references and targets

- Kind / priority: identity-reference / P0
- Impact: family:configuration:equation, family:configuration:dimension-link, family:sketchdimensions:linked-dimension; decode, write, verify. Public writes/conversions refuse affected unresolved inputs, not all equations.
- Cheapest next evidence: Inspect affected equation and parameter-owner graph; compare target-only changes and hold out duplicate names.
- Source: Documentation/Changes/Research/SolidWorksEquationBindings.md § SOLIDWORKS dimension references in equations; candidate mentions: C39, C41, C61, C67, C68, C69, C86, C87

### R20: native-only feature-timeline definitions: document/folder, sketch references, datums, lights, origins, user operations and sheet-metal contexts

- Kind / priority: unknown / P0
- Impact: family:document:part-document, family:state:feature-order, family:state:parent-child-dependencies; decode, write, verify. 2,449 observations are not 2,449 feature families; overlaps R4.
- Cheapest next evidence: Group existing ledger pointers by owner and trace representative loaders against controls.
- Source: Documentation/Reference/Research/OfflinePartSemanticBacklog.md § SOLIDWORKS priorities

### R21: four ambiguously bound inch dimensions; native-name and legacy-property-layout diagnostics

- Kind / priority: unknown / P1
- Impact: family:document:document-units, family:document:document-properties, family:sketchdimensions:linear-dimension; decode, write, verify. Composite item contains distinct classes.
- Cheapest next evidence: Reconcile inch owners and roles; inspect legacy-property and native-name diagnostics separately.
- Source: Documentation/Reference/Research/OfflinePartSemanticBacklog.md § SOLIDWORKS priorities

### R22: retained-byte semantic observations

- Kind / priority: unknown / P1
- Impact: family:document:part-document, family:strictdata:unknown-record-retention; decode, write, verify. 12,010 overlapping observations are not unique bytes or fields; overlaps R4 and R20.
- Cheapest next evidence: Cluster receipt pointers by owner and use loader paths and controls to distinguish input, cache and bookkeeping.
- Source: Documentation/Reference/Research/OfflinePartSemanticBacklog.md § SOLIDWORKS priorities

### C2: Independent varying diameter copy

- Kind / priority: unknown / P1
- Impact: family:sketchconics:circle, family:sketchdimensions:diameter-dimension; decode, write, verify. Not either identified returned cache; purpose is unknown.
- Cheapest next evidence: Inspect display loader and existing diameter-only sweep; hold out a diameter and unrelated geometry change.
- Source: re/solidworks/SketchDimensionByteMap.md § P02: CircleSketch, Contents/Config-0-ResolvedFeatures (line 119); candidate mentions: C2

### C4: Annular Boss five end-property words

- Kind / priority: unknown / P0
- Impact: family:extrude:boss-base-extrude, family:extrude:surface-extrude; decode, write, verify. Names known, source values and generation policy unresolved; not all proven inputs.
- Cheapest next evidence: Compare unchanged rebuild/save, depth-only and one cap/surface setting with typed reader and topology evidence.
- Source: re/solidworks/WriterResearch/AnnularBoss/BossBase.md § Signed end properties (line 67); candidate mentions: C4, C5, C6, C8

### C7: Empty display view-tag archive-condition selection

- Kind / priority: unknown / P2
- Impact: family:sketchdimensions:linear-dimension, family:strictdata:annotation-layout; write, verify. Identical null outputs do not distinguish branches; drawing impact is hypothetical.
- Cheapest next evidence: Inspect display-handle condition; compare populated versus absent view references.
- Source: re/solidworks/WriterResearch/DisplayHandle.md § Reference fields and dimension ownership (line 38); candidate mentions: C7

### C13: Revolve axis intra-sketch entity reference

- Kind / priority: identity-reference / P1
- Impact: family:revolve:boss-base-revolve, family:sketchlines:centerline; decode, write, verify. Historical finding; newer bounded axis work may resolve portions.
- Cheapest next evidence: First inspect newer axis ownership; if branch remains open, compare axis-only retargets and hold out another profile.
- Source: re/solidworks/features/Revolve.md § 9. Limits of this work (line 432); candidate mentions: C13, C20

### C19: Origin ProfileState semantic role

- Kind / priority: unknown / P2
- Impact: family:document:origin-and-primary-planes, family:strictdata:native-metadata; decode, write, verify. Location and width known, effect unclassified.
- Cheapest next evidence: Trace Origin loader; compare repeated no-op saves and one profile-state edit.
- Source: re/solidworks/records/P03DatumRecordOwnership.md § P03 datum and Origin record differences (line 45); candidate mentions: C19

### C29: Legacy versus modern property-manager layout and owner

- Kind / priority: version-envelope / P1
- Impact: family:document:document-properties, family:properties:custom-property; decode, write, verify. Do not remove unknown property state or infer all modern property handling fails.
- Cheapest next evidence: Compare existing legacy and generation-19000 property graphs and directory owners; add literal-property-only contrast if needed.
- Source: re/solidworks/records/VendorBlindBossSourceAdmission.md § Base reader and independent controls (line 25); candidate mentions: C29

### C32: Fusion saved material aliases, textures and mappings

- Kind / priority: unknown / P2
- Impact: no applicable SOLIDWORKS catalogue scope; Fusion item; decode, write, verify. Outside SOLIDWORKS catalogue; Fusion implementation not independently checked.
- Cheapest next evidence: Inspect Fusion saved-material loader; vary one alias, texture or mapping per pair and hold out another material.
- Source: Documentation/Reference/Research/AutomationSteps.md § A05 integration and semantic qualification (line 863); candidate mentions: C32

### C33: Fusion signed-depth driving-copy ownership

- Kind / priority: parametric input / P1
- Impact: no applicable SOLIDWORKS catalogue scope; Fusion item; decode, write, verify. Outside SOLIDWORKS catalogue; two matching locations do not establish rebuild driver.
- Cheapest next evidence: Trace Fusion depth loader on paired saves; change depth only and reopen/rebuild with another signed value as holdout.
- Source: Documentation/Reference/Research/AutomationSteps.md § Reconciled remote evidence and current limits (line 1336); candidate mentions: C33

### C52: Historical neutral control Sketch1 selection target

- Kind / priority: identity-reference / P1
- Impact: family:sketch:sketch-support, family:document:persistent-identity; decode, verify. Specific dangling-reference example, not proof of general native-format defect.
- Cheapest next evidence: Inspect source-bound selection resolution, compare a separately retargeted sketch.
- Source: Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md § Actual behavior (line 10); candidate mentions: C52, C53

### C62: N_Axis selection on renumbered rectangle sketch

- Kind / priority: identity-reference / P1
- Impact: family:sketch:planar-sketch, family:document:persistent-identity; decode, write, verify. Readback reports differences; names do not prove a renumbering rule.
- Cheapest next evidence: Compare exact-reader identity maps and trace selector; hold out a separately renumbered sketch.
- Source: Documentation/Changes/Research/Encoder/ConstrainedBoss/ConstrainedBossSdkReadback.md § Verification (line 26); candidate mentions: C62

### C66: Principal-support scanner opaque-tag semantics

- Kind / priority: unknown / P2
- Impact: family:sketch:sketch-support; decode, verify. Tag remains opaque, distinct from R14.
- Cheapest next evidence: Trace tag through owner and class-map loader and compare a principal-plane contrast.
- Source: Documentation/Changes/Research/PrincipalSupportEvidence.md § Principal sketch support evidence (line 5); candidate mentions: C66

### C75: Unresolved sketch geometry

- Kind / priority: unknown / P0
- Impact: family:sketch:planar-sketch; decode, write, verify. Aggregate refusal class, not one field; affected inputs only.
- Cheapest next evidence: Inspect a retained geometry record and control, trace its loader, hold out another shape.
- Source: Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md § Native field write refusal (line 3); candidate mentions: C75

### C75b: Unresolved constraint operand bindings

- Kind / priority: identity-reference / P0
- Impact: family:sketch:planar-sketch, family:sketchrelations:coincident-relation; decode, write, verify. Illustrative scope; source describes a general refusal class.
- Cheapest next evidence: Trace ordered operand owners in existing empty-reference cases; hold out another relation.
- Source: Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md § Native field write refusal (line 3)

### C75c: Unresolved extrusion termination values

- Kind / priority: parametric input / P0
- Impact: family:extrude:boss-base-extrude, family:extrude:cut-extrude; decode, write, verify. Do not infer numeric mapping; affected inputs only.
- Cheapest next evidence: Separate native None from numeric termination codes in existing receipts; inspect loader and compare one end condition.
- Source: Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md § Native field write refusal (line 3); candidate mentions: C77

### C78: Offset-plane support-parameter owner link

- Kind / priority: identity-reference / P0
- Impact: family:planes:offset-plane, family:sketch:sketch-support; decode, write, verify. Identified wrapper/display members do not complete the graph.
- Cheapest next evidence: Continue existing partial source graph and correlate 15-to-18-to-15 offset edit; hold out another plane.
- Source: Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksOffsetPlaneOwnershipInspection.md § SOLIDWORKS offset-plane source ownership inspection (line 5); candidate mentions: C78

### C96: Blind-depth enclosing display unresolved fields

- Kind / priority: unknown / P2
- Impact: family:extrude:boss-base-extrude, family:strictdata:annotation-layout; write, verify. Fields not individually identified; overlaps C7.
- Cheapest next evidence: Use display loader and depth-only controls to enumerate members before a single-field sweep.
- Source: Documentation/Changes/Research/Writers/SolidWorksWriterResearch.md § SOLIDWORKS writer research for a rectangular blind boss (line 24); candidate mentions: C96

### C100: Thin-extrusion ancillary field meanings

- Kind / priority: unknown / P1
- Impact: family:extrude:thin-extrude; decode, write, verify. Mode 3, cap ends and bends are unsupported domains, not proven individual missing fields.
- Cheapest next evidence: Inspect thin-intent packet and ancillary loader; vary one option or D6 edit and hold out another profile.
- Source: Documentation/Changes/Solidworks/Inspection/Parts/SolidworksBoundThinIntent.md § Inspect source-owned SOLIDWORKS thin extrusion intent (line 13); candidate mentions: C100

### C103: Standalone rectangle partition delta byte

- Kind / priority: unknown / P2
- Impact: family:sketch:planar-sketch, family:strictdata:unknown-record-retention; decode, write, verify. Delta uninterpreted; bounded zero-body projection does not qualify partition state.
- Cheapest next evidence: Compare repeated-save and dimension-edit cases and trace partition loader; use a no-op save if needed.
- Source: Documentation/Changes/Solidworks/Inspection/Parts/SolidworksStandaloneRectangleRoster.md § Standalone SOLIDWORKS rectangle body roster (line 5); candidate mentions: C103, C104

### C62b: Unsupported simple-surface identity representation schema

- Kind / priority: unknown / P1
- Impact: family:document:part-document; decode, write, verify. Both readbacks report an unsupported schema; exact semantics and wider applicability remain unverified.
- Cheapest next evidence: Inspect the typed representation class registry and loader for the existing affected source and candidate; compare an independent surface-owner control.
- Source: Documentation/Changes/Research/Encoder/ConstrainedBoss/ConstrainedBossSdkReadback.md § Verification (line 26)

### C65b: Unbound angular dimension native value and unit

- Kind / priority: parametric input / P1
- Impact: family:document:part-document; decode, write, verify. An unbound angle retains display degrees without a native value/unit; the exact angle family is not identified.
- Cheapest next evidence: Trace the angular display and driving-parameter owners in an existing affected input; compare an angle-only edit and hold out another angle.
- Source: Documentation/Changes/Research/Inference/SolidWorksDimensionProvenance.md § SOLIDWORKS dimension provenance (line 3)

## Candidate review ledger

| Candidate | Decision | Source | Reason |
| --- | --- | --- | --- |
| C1 | drop | re/solidworks/DecodedPromotion20261127/Inventory.md:37 § Production support and decoded families | Broad feature-family grammar, not a field. |
| C2 | confirmed → C2 | re/solidworks/SketchDimensionByteMap.md:119 § P02: CircleSketch, Contents/Config-0-ResolvedFeatures | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C3 | drop | re/solidworks/UnresolvedDecodes.md:172 § Groups by feature family | Cohort-wide receipt pattern, aggregate R4/R20. |
| C4 | confirmed → C4 | re/solidworks/WriterResearch/AnnularBoss/BossBase.md:67 § Signed end properties | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C5 | confirmed → C4 | re/solidworks/WriterResearch/AnnularBoss/TerminalSequence.md:9 § Annular Boss partition bridge and terminal sequence | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C6 | confirmed → C4 | re/solidworks/WriterResearch/AnnularBoss/TerminalSequence.md:65 § Continuous spans and separate end properties | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C7 | confirmed → C7 | re/solidworks/WriterResearch/DisplayHandle.md:38 § Reference fields and dimension ownership | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C8 | confirmed → C4 | re/solidworks/WriterResearch/Resolved/EndMap.md:32 § Archive controls | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C9 | drop | re/solidworks/WriterResearch/SavedLineBoss/SavedLineResolved.md:35 § Saved Front straight-line Boss resolved feature writing | Generic refusal controls, no identified unknown field. |
| C10 | confirmed → R15 | re/solidworks/WriterResearch/VisualStateWire.md:39 § Component owner and reference fields | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C11 | drop | re/solidworks/archive/Grammar.md:13 § `Contents/Config-0-ResolvedFeatures` — serialization grammar | Confidence vocabulary, not a field. |
| C12 | drop | re/solidworks/container/OpenSourceCodec.md:45 § Candidates and limits | Product coverage limits, no named field. |
| C13 | confirmed → C13 | re/solidworks/features/Revolve.md:432 § 9. Limits of this work | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C14 | drop | re/solidworks/records/ConfigZero.md:540 § 7. Historical byte accounting, before and after (superseded) | Superseded historical byte accounting. |
| C15 | drop | re/solidworks/records/EmptyCutPropertyOwner.md:25 § Source to JSON to generated substreams | Guard against unknown owners, not a demonstrated unknown in empty controls. |
| C16 | drop | re/solidworks/records/FeatureCorpus.md:13 § Top plane stepped pin revolution | Bounded trace says no opaque spans. |
| C17 | drop | re/solidworks/records/LayoutSchema.md:119 § A concrete slot name binds an external class by identity | Generic refusal of unspecified polymorphic index. |
| C18 | drop | re/solidworks/records/LiteralPartTextReaderSlice2026.md:50 § Reproduction | Payload/support refusals without individual field. |
| C19 | confirmed → C19 | re/solidworks/records/P03DatumRecordOwnership.md:45 § P03 datum and Origin record differences | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C20 | confirmed → C13 | re/solidworks/records/P05TypedRevolveAxisBoundary.md:68 § Verified selected owner | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C21 | drop | re/solidworks/records/PrincipalSupportCandidates.md:25 § Layout observations | Explicitly resolved ownership boundary. |
| C22 | confirmed → R14 | re/solidworks/records/PrincipalSupportCandidates.md:68 § Implementation and unresolved proof | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C23 | confirmed → R14 | re/solidworks/records/PrincipalSupportCandidates.md:70 § Implementation and unresolved proof | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C24 | drop | re/solidworks/records/Resolvedfeatures.md:7 § `Contents/Config-0-ResolvedFeatures` — segmentation, header semantics, and the field-program debt | Says invariant census is not opaque payload. |
| C25 | drop | re/solidworks/records/Resolvedfeatures.md:12 § `Contents/Config-0-ResolvedFeatures` — segmentation, header semantics, and the field-program debt | Traced rectangle has no unknown block. |
| C26 | drop | re/solidworks/records/Resolvedfeatures.md:76 § 2. `moCompRefPlane_c` run 1 — a conditional basis block, not an opaque run | Historical opaque classification explained by ownership evidence. |
| C27 | drop | re/solidworks/records/Resolvedfeatures.md:307 § 6.2 What the invariant statistic means | Invariant statistic is not opaque run; unnamed scalars not identified. |
| C28 | drop | re/solidworks/records/Serialize.md:13 § Per-class field layouts of `Contents/Config-0-ResolvedFeatures`, recovered from the code | Defines unresolved status, not field. |
| C29 | confirmed → C29 | re/solidworks/records/VendorBlindBossSourceAdmission.md:25 § Base reader and independent controls | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C30 | drop | re/solidworks/records/VendorBlindBossSourceAdmission.md:27 § Base reader and independent controls | Aggregate comparison without field identity. |
| C31 | drop | Documentation/Reference/Research/AutomationPlan.md:59 § Existing assets and revision boundaries | Fusion ledger reference only. |
| C32 | confirmed → C32 | Documentation/Reference/Research/AutomationSteps.md:863 § A05 integration and semantic qualification | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C33 | confirmed → C33 | Documentation/Reference/Research/AutomationSteps.md:1336 § Reconciled remote evidence and current limits | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C34 | drop | Documentation/Reference/Research/NeutralContractAudit.md:29 § Artifact design | Receipt requirements, not native field. |
| C35 | drop | Documentation/Reference/Research/OfflinePartSemanticBacklog.md:10 § Scope and evidence | Ledger pointer without specific field. |
| C36 | drop | Documentation/Reference/Research/OfflinePartSemanticBacklog.md:12 § Scope and evidence | Evidence limitation, not field. |
| C37 | drop | Documentation/Reference/Research/OfflinePartSemanticBacklog.md:15 § Scope and evidence | Replay outcome, not field. |
| C38 | drop | Documentation/Reference/Research/SolidworksResearchReader.md:34 § Procedure | Generic instruction to retain entries. |
| C39 | confirmed → R19 | Documentation/Reference/Research/SolidworksResearchReader.md:82 § Evidence contract | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C40 | confirmed → R7 | Documentation/Reference/Research/SolidworksResearchReader.md:137 § Discovery census | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C41 | confirmed → R19 | Documentation/Reference/Research/SolidworksResearchReader.md:170 § Related information | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C42 | drop | Documentation/Gotchas/Conversion/Solidworks/Archive/Configuration/UnitTablesInheritClassSlots.md:7 § Configuration unit tables inherit class slots | Inherited-slot error is misuse, not missing field. |
| C43 | confirmed → R16 | Documentation/Gotchas/Conversion/Solidworks/Archive/Properties/RevisionUsersCanAccumulate.md:13 § Native saves can add a revision user | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C44 | drop | Documentation/Gotchas/Conversion/Solidworks/ColdReadCliGuardDelegation.md:7 § Cold part qualification differs from generic portable qualification | CLI qualification policy, no named field. |
| C45 | drop | Documentation/Gotchas/Conversion/Solidworks/Readers/OriginOwnerPoseFallback.md:5 § Expectation | Generic fallback for unrecognized origin. |
| C46 | drop | Documentation/Gotchas/Conversion/Solidworks/Readers/OriginOwnerPoseFallback.md:10 § Actual behavior | Historical parser exception, not field. |
| C47 | drop | Documentation/Gotchas/Conversion/Solidworks/Readers/OriginOwnerPoseFallback.md:16 § Required handling | Pose-mismatch fallback, not specific field. |
| C48 | drop | Documentation/Gotchas/Conversion/Solidworks/Readers/PrincipalSupportRefusalOrder.md:5 § Expectation | Test expectation, not actual missing field. |
| C49 | drop | Documentation/Gotchas/Conversion/Solidworks/Readers/StandaloneSketchBodyRosterIsNotPartitionFingerprint.md:15 § Workaround | Projection preconditions and generic guard. |
| C50 | drop | Documentation/Gotchas/Conversion/Solidworks/Readers/StandaloneSketchBodyRosterIsNotPartitionFingerprint.md:17 § Workaround | Generic preservation guidance, no particular field. |
| C51 | drop | Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md:5 § Expectation | Comparison-status warning. |
| C52 | confirmed → C52 | Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md:10 § Actual behavior | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C53 | confirmed → C52 | Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md:11 § Actual behavior | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C54 | drop | Documentation/Gotchas/Research/Comparison/SelfComparisonReferences.md:18 § Workaround | Comparison guidance; C52 captures example. |
| C55 | drop | Documentation/Gotchas/Research/Readers/ConstrainedBoss/PinnedReaderJsonSchema.md:5 § Reader JSON belongs to its SDK revision | Mixed-version comparator workaround, not native field. |
| C56 | drop | Documentation/Gotchas/Research/Workers/SolidWorks/Draft/DraftFaceArraySetterFault.md:3 § Redundant draft face-array setter faults before saving | Automation setter failure before saving. |
| C57 | drop | Documentation/Gotchas/Research/Workers/SolidWorks/OwnedNativeAttachment.md:45 § Native profile inside a supervised worker | Worker environment hypothesis, not native field. |
| C58 | drop | Documentation/Changes/Research/Automation/ReadScoreboard.md:20 § Behaviour | Scoreboard summary description. |
| C59 | drop | Documentation/Changes/Research/Builders/ScaleRollbackSourceIdentity.md:19 § Independent scale rollback source identity | Unresolved decode outcomes without field location. |
| C60 | drop | Documentation/Changes/Research/Decoding/MergedDecoderReplay.md:28 § Progress and verification | Replay inventory outcome, no named field. |
| C61 | confirmed → R19 | Documentation/Changes/Research/DirectAdapterWriteSafeguards.md:4 § Direct adapter write safeguards | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C62 | confirmed → C62, C62b | Documentation/Changes/Research/Encoder/ConstrainedBoss/ConstrainedBossSdkReadback.md:26 § Verification | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C63 | drop | Documentation/Changes/Research/Inference/IdentifyResearchInput.md:5 § Identify a research input by content | Input-identification hypothesis, not specific field. |
| C64 | drop | Documentation/Changes/Research/Inference/PairedScalarChanges.md:5 § Comparing scalar records across a controlled edit | Generic paired-change methodology warning. |
| C65 | confirmed → R18, C65b | Documentation/Changes/Research/Inference/SolidWorksDimensionProvenance.md:3 § SOLIDWORKS dimension provenance | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C66 | confirmed → C66 | Documentation/Changes/Research/PrincipalSupportEvidence.md:5 § Principal sketch support evidence | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C67 | confirmed → R19 | Documentation/Changes/Research/Qualification/ReidentifiedWriteMarkers.md:3 § Retained semantic markers survive source relabeling | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C68 | confirmed → R19 | Documentation/Changes/Research/Qualification/ReidentifiedWriteMarkers.md:9 § Verification and limits | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C69 | confirmed → R19 | Documentation/Changes/Research/Qualification/ReidentifiedWriteMarkers.md:11 § Verification and limits | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C70 | drop | Documentation/Changes/Research/Readers/Comparison/BulkDecodedComparison.md:36 § Verification | Comparison error precedence. |
| C71 | drop | Documentation/Changes/Research/Readers/Comparison/ConstrainedBossDirectionOwner.md:21 § Verification | Aggregate outcome; specific N_Axis is C62. |
| C72 | drop | Documentation/Changes/Research/Readers/Comparison/FusionSourceBossProbe.md:13 § Source-derived positive XY Fusion Boss candidates | Generic retained definitions, aggregate R4. |
| C73 | drop | Documentation/Changes/Research/Readers/Comparison/NeutralReaderWorker.md:58 § Retained artifacts and qualification | Artifact qualification boundary, not field. |
| C74 | drop | Documentation/Changes/Research/Readers/Comparison/Ownership/FirstBodyResearchCompatibility.md:9 § First-body research compatibility | Aggregate comparison outcome. |
| C75 | confirmed → C75 | Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md:3 § Native field write refusal | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C76 | drop | Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md:21 § Native field write refusal | Guard policy, not named field. |
| C77 | confirmed → C75c | Documentation/Changes/Research/Readers/NativeFieldWriteRefusal.md:35 § Verification | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C78 | confirmed → C78 | Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksOffsetPlaneOwnershipInspection.md:5 § SOLIDWORKS offset-plane source ownership inspection | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C79 | drop | Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksSymmetricAndOffsetIntent.md:11 § Verification | Broad corpus retains records without naming a field. |
| C80 | drop | Documentation/Changes/Research/Readers/SolidWorks/Intent/SolidWorksTwoDirectionExtentOwners.md:5 § SOLIDWORKS two-direction extrusion owners | Unknown combinations outside proof, not a demonstrated missing field. |
| C81 | drop | Documentation/Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md:20 § SOLIDWORKS radial boss discovery readback | Radial owner/slot resolved later in Circular profile return for same cohort; remaining graph nonspecific. |
| C82 | drop | Documentation/Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md:34 § Circular profile return | Remaining boss graph is broad qualification boundary. |
| C83 | drop | Documentation/Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md:52 § Packaged circular boss readback | Fallback guard for inconsistent joins. |
| C84 | drop | Documentation/Changes/Research/Readers/SolidWorks/SolidWorksScopedNeutral.md:3 § Read both bodies and the saved Cut policy in SOLIDWORKS | Conditional diagnostic on failed join. |
| C85 | drop | Documentation/Changes/Research/Readers/SolidWorks/SolidworksAnnularDesignCandidate.md:6 § SOLIDWORKS annular design candidate | Says fields preserved without naming them. |
| C86 | confirmed → R19 | Documentation/Changes/Research/SolidWorksEquationBindings.md:3 § SOLIDWORKS dimension references in equations | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C87 | confirmed → R19 | Documentation/Changes/Research/SolidWorksEquationBindings.md:9 § SOLIDWORKS dimension references in equations | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C88 | drop | Documentation/Changes/Research/Solidworks/BlindBossDecodeAudit.md:18 § Source and execution | Receipt count only. |
| C89 | drop | Documentation/Changes/Research/Solidworks/SolidworksNativeBossComparison.md:42 § Verification and limits | Aggregate geometry/properties/body ownership without field identity. |
| C90 | confirmed → R17 | Documentation/Changes/Research/Solidworks/SolidworksNativeCompositionVerification.md:7 § Verify combined SOLIDWORKS sketch and presentation | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C91 | drop | Documentation/Changes/Research/Supervisor/TwoPadCentroidPilot.md:33 § Observe a live pilot inference on two-pad mass data | Hypothesis lacks holdout, not field. |
| C92 | drop | Documentation/Changes/Research/Verification/NativeReferenceContracts.md:9 § Collect native origin and empty direction references | Full comparison open without particular field. |
| C93 | drop | Documentation/Changes/Research/Writers/Partition/SolidWorksGhostWorldRows.md:3 § SOLIDWORKS ghost World and attribute rows | Formerly unknown counters are identified. |
| C94 | drop | Documentation/Changes/Research/Writers/SolidWorks/Boss/SolidWorksPortableBossSupport.md:3 § SOLIDWORKS portable boss support qualification | Support guard, not a specific unknown beyond R14. |
| C95 | drop | Documentation/Changes/Research/Writers/SolidWorks/Boss/SolidWorksPortableBossSupport.md:5 § SOLIDWORKS portable boss support qualification | Negative guard controls. |
| C96 | confirmed → C96 | Documentation/Changes/Research/Writers/SolidWorksWriterResearch.md:24 § SOLIDWORKS writer research for a rectangular blind boss | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C97 | drop | Documentation/Changes/Solidworks/Archive/Configuration/SolidworksPopulatedGhostRead.md:7 § SOLIDWORKS populated ghost configuration reads | Generic unknown-class refusal. |
| C98 | drop | Documentation/Changes/Solidworks/Archive/Configuration/SolidworksPopulatedGhostRead.md:16 § SOLIDWORKS populated ghost configuration reads | Controls include unknown ownership, not an actual missing field. |
| C99 | drop | Documentation/Changes/Solidworks/Archive/SolidworksConfigUnitTables.md:11 § SOLIDWORKS configuration unit tables | Class-slot validation and bounded admission, not demonstrated missing field. |
| C100 | confirmed → C100 | Documentation/Changes/Solidworks/Inspection/Parts/SolidworksBoundThinIntent.md:13 § Inspect source-owned SOLIDWORKS thin extrusion intent | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C101 | drop | Documentation/Changes/Solidworks/Inspection/Parts/SolidworksOriginSupportOwner.md:19 § SOLIDWORKS Origin support owner | Comparison differences without field identity. |
| C102 | drop | Documentation/Changes/Solidworks/Inspection/Parts/SolidworksPlanePlacement.md:63 § Verification | Contradictory mutation rejection order. |
| C103 | confirmed → C103 | Documentation/Changes/Solidworks/Inspection/Parts/SolidworksStandaloneRectangleRoster.md:5 § Standalone SOLIDWORKS rectangle body roster | The source identifies an unresolved field or the same bounded issue; see linked classification. |
| C104 | confirmed → C103 | Documentation/Changes/Solidworks/Inspection/Parts/SolidworksStandaloneRectangleRoster.md:7 § Standalone SOLIDWORKS rectangle body roster | The source identifies an unresolved field or the same bounded issue; see linked classification. |
