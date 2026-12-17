# Scheduled investigation windows

Only explicitly supplied windows are dated; undated work has no assumed duration or delivery date. See [the interactive scheduling board](Board.html) for every recorded scope and current delivery.

![Calendar Gantt](Gantt.svg)

## Dependencies

```mermaid
flowchart LR
  B01["B01: Supported version, feature and route matrix"]
  B02["B02: Independent paired semantic qualification"]
  B03["B03: Graph comparison and proven format rules"]
  B02 --> B03
  B04["B04: Portable neutral-to-native writers"]
  B03 --> B04
  B05["B05: First bidirectional editable conversion"]
  B02 --> B05
  B03 --> B05
  B04 --> B05
  B06["B06: Ordinary part histories and schema coverage"]
  B05 --> B06
  B07["B07: Complete assembly, configuration and drawing semantics"]
  B06 --> B07
  B08["B08: Integrate existing native-format and evidence work"]
  B09["B09: Remaining CAD family adapters"]
  B01 --> B09
  B05 --> B09
  B10["B10: CLI workflow and error usability"]
  B11["B11: Documentation accuracy, accessibility and evaluation"]
  B12["B12: Directional conversion acceptance matrix"]
  B01 --> B12
  B13["B13: Unattended research and operating evidence"]
  A07 --> B13
  A08 --> B13
  A14 --> B13
  B14["B14: Release, runtime and security qualification"]
  B10 --> B14
  B11 --> B14
  B12 --> B14
  A01["A01: Neutral contract and capability audit"]
  A02["A02: Pinned corpus and paired authoring specifications"]
  A01 --> A02
  A03["A03: Durable evidence store and job controller"]
  A01 --> A03
  A04["A04: SOLIDWORKS â†’ neutral reader integration"]
  A01 --> A04
  A05["A05: Fusion â†’ neutral reader integration"]
  A01 --> A05
  A06["A06: Semantic graph comparison"]
  A04 --> A06
  A05 --> A06
  A07["A07: Bounded deterministic inference and priority scheduler"]
  A03 --> A07
  A06 --> A07
  A08["A08: Controlled sample and trace workers"]
  A09["A09: Scoped field maps and typed codec candidates"]
  A07 --> A09
  A10["A10: Optional model investigation packets"]
  A07 --> A10
  A08 --> A10
  A09 --> A10
  A11["A11: Portable neutral â†’ Fusion writer"]
  A01 --> A11
  A06 --> A11
  A09 --> A11
  A12["A12: Portable neutral â†’ SOLIDWORKS writer"]
  A01 --> A12
  A06 --> A12
  A09 --> A12
  A13["A13: Bidirectional native acceptance"]
  A04 --> A13
  A05 --> A13
  A08 --> A13
  A11 --> A13
  A12 --> A13
  A14["A14: Independent remote compatibility and regression gates"]
  A03 --> A14
  A15["A15: Unattended operation, reports and forecast pilot"]
  A07 --> A15
  A08 --> A15
  A14 --> A15
  A16["A16: Broader features and additional CAD families"]
  A13 --> A16
  A15 --> A16
  A08c-ScaleBody["A08c-ScaleBody: Uniform origin scale qualification"]
  A08c-NeutralDraft["A08c-NeutralDraft: Inward neutral draft controls"]
  A08b-DisjointValidation["A08b-DisjointValidation: Frozen exposure gate for independent registered decoder validation"]
  A08 --> A08b-DisjointValidation
  CliAutomaticWorkflow["CliAutomaticWorkflow: Automatic catalogue workflow and cross platform native verification hosts"]
  B10 --> CliAutomaticWorkflow
  ReviewerCompleteInputs20261129["ReviewerCompleteInputs20261129: Complete immutable source access and verified input caching"]
  ReviewerCoverage --> ReviewerCompleteInputs20261129
  CaptureRpcRecovery["CaptureRpcRecovery: Count SOLIDWORKS RPC recovery independently of unrelated retries"]
  A03 --> CaptureRpcRecovery
  A08 --> CaptureRpcRecovery
  ReviewerViewCoverage["ReviewerViewCoverage: Exact reconstruction for omitted generated planning views"]
  ReviewerCoverage --> ReviewerViewCoverage
  ReviewerCloudflare["ReviewerCloudflare: Free webhook acknowledgement and fast hosted account review"]
  ReviewerInline --> ReviewerCloudflare
  ReviewerLatency["ReviewerLatency: Immediate mention response and bounded review runtime"]
  ReviewerInline --> ReviewerLatency
  ReviewerInline["ReviewerInline: Native inline findings and mention driven advisory approval"]
  ReviewerPresentation["ReviewerPresentation: Readable native review verdicts findings and verification"]
  ReviewerCoverage["ReviewerCoverage: Verified generated planning coverage for account reviews"]
  ReviewerHosted["ReviewerHosted: Hosted reviewer runtime and message lifecycle acceptance"]
  ReviewerContinuous["ReviewerContinuous: Review each proposed revision independently of approval gates"]
  ReviewerLiveEvidence["ReviewerLiveEvidence: Live review base and mergeability qualification"]
  ReviewerReactions["ReviewerReactions: Mention review lifecycle reactions"]
  ReviewerRuntime["ReviewerRuntime: Explicit default review model and reasoning"]
  ReviewerBranding["ReviewerBranding: Organization reviewer app name and logo"]
  ReviewerMentions["ReviewerMentions: Trusted collaborator mention review requests"]
  AccountReviewer["AccountReviewer: Account authenticated review and GitHub App approval"]
  PlanningViews["PlanningViews: Repository planning register and dependency Gantt"]
  FusionRevolveContrast["FusionRevolveContrast: Unequal two-sided construction-axis revolve contrasts"]
  UiInspector["UiInspector: Local decoded-document and evidence inspector"]
  B01 --> UiInspector
  UiConversion["UiConversion: Conversion setup and route eligibility interface"]
  B01 --> UiConversion
  B12 --> UiConversion
  UiPreservation["UiPreservation: Preservation differences and refusal explanation interface"]
  B12 --> UiPreservation
  UiResearch["UiResearch: Research queue and blocked-work interface"]
  A03 --> UiResearch
  UxAccessibility["UxAccessibility: Keyboard navigation and accessible status reporting"]
  UiInspector --> UxAccessibility
  UxCli["UxCli: CLI workflow and recovery improvements"]
  B10 --> UxCli
  UiPlanning["UiPlanning: Planning board schedule editing and scope discovery"]
  AgentDispatch["AgentDispatch: Direct local and Hoplite agent dispatch"]
  A03 --> AgentDispatch
  UiPlanning --> AgentDispatch
  AutomationRegisterFreshness["AutomationRegisterFreshness: Regenerate planning views after the PR288 register correction"]
  PlanningViews --> AutomationRegisterFreshness
  ReviewerMateriality["ReviewerMateriality: Proportionate reviewer acceptance"]
  ReviewerPatchBudget["ReviewerPatchBudget: Complete source snapshots within the encoded review budget"]
  ReviewerHosted --> ReviewerPatchBudget
  ReviewerDiagnostics["ReviewerDiagnostics: Sanitized model execution diagnostics"]
  ReviewerExecutionResume["ReviewerExecutionResume: Resume unfinished source assessment in the exact model session"]
  A11b-GeneratedSnapshot20261126["A11b-GeneratedSnapshot20261126: Independent fixed-corner Fusion snapshot research"]
  A05 --> A11b-GeneratedSnapshot20261126
  A05c-FusionLegacyAppearanceDescriptor20261126["A05c-FusionLegacyAppearanceDescriptor20261126: Fusion legacy appearance declaration and logical property streams"]
  A05 --> A05c-FusionLegacyAppearanceDescriptor20261126
  ReviewerConcurrency["ReviewerConcurrency: Fifteen independently authenticated review slots"]
  ReviewerContextBudget["ReviewerContextBudget: Bound review context and retain safe usage counters"]
  ReviewerAuthorizedLimits["ReviewerAuthorizedLimits: Authorize one-dollar reviews and forty-dollar daily pool"]
  Pr404QueueSecurity["Pr404QueueSecurity: Repair PR 404 queue gates and embedded assembly mesh filtering"]
  ReviewerSourcePages["ReviewerSourcePages: Reduce review round trips with larger bounded source pages"]
  Pr403QueueSecurity["Pr403QueueSecurity: Repair PR 403 inherited queue security and process fixtures"]
  ReviewerBudgetCompletion["ReviewerBudgetCompletion: Budget sized review completion and one dollar twenty allowance"]
  ReviewerExecutionDeadline["ReviewerExecutionDeadline: Bound review execution and publish failures"]
  ReviewerBudgetBootstrap["ReviewerBudgetBootstrap: Bootstrap the authorized 120 cent review allowance"]
  ReviewerDailyBudget100["ReviewerDailyBudget100: Raise the shared daily review allowance to one hundred dollars"]
  ScopedChangedCodeApproval["ScopedChangedCodeApproval: Approve completed five point scoped changed code reviews"]
  Pr405QueueSecurity["Pr405QueueSecurity: Repair native dispatch queue security and integration findings"]
  ReviewRuntimeScannerIntegration["ReviewRuntimeScannerIntegration: Integrate shared runtime isolation flags with complete source delivery"]
  ReviewerCompleteInputs20261129 --> ReviewRuntimeScannerIntegration
  ReaderWriterSwarmDelivery["ReaderWriterSwarmDelivery: Coordinate complete reader and writer implementation"]
  SwarmSolidworksClosure["SwarmSolidworksClosure: Implement SOLIDWORKS reader and writer semantic closure"]
  A04 --> SwarmSolidworksClosure
  A12 --> SwarmSolidworksClosure
  SwarmFusionClosure["SwarmFusionClosure: Implement Fusion reader and writer semantic closure"]
  A05 --> SwarmFusionClosure
  A11 --> SwarmFusionClosure
  SwarmSharedClosure["SwarmSharedClosure: Implement shared conversion and independent native verification"]
  A03 --> SwarmSharedClosure
  A06 --> SwarmSharedClosure
  A08 --> SwarmSharedClosure
  A13 --> SwarmSharedClosure
  A16-DecodedReadWrite20261127["A16-DecodedReadWrite20261127: Decoded SOLIDWORKS and Fusion SDK/CLI read write programme"]
  A04 --> A16-DecodedReadWrite20261127
  A05 --> A16-DecodedReadWrite20261127
  A11 --> A16-DecodedReadWrite20261127
  A12 --> A16-DecodedReadWrite20261127
  A13 --> A16-DecodedReadWrite20261127
  A14 --> A16-DecodedReadWrite20261127
  A11-GeneratedOffsetSpan20261127["A11-GeneratedOffsetSpan20261127: Source free circular offset span generation"]
  A11-CircularStatePromotion20261127["A11-CircularStatePromotion20261127: Circular typed state preservation and candidate qualification"]
  A12-ReverseBlindBoss20261127["A12-ReverseBlindBoss20261127: Reversed cold blind boss reading and guarded preparation"]
  A11-DualDraftGeometry20261127["A11-DualDraftGeometry20261127: Independent circular draft geometry and complete mass proof"]
  A11-DualDraftRead20261127["A11-DualDraftRead20261127: Bounded independent XY circular draft SDK/CLI reads"]
  A11-DualDraftGeometry20261127 --> A11-DualDraftRead20261127
  A11-DualDraftFrame20261127["A11-DualDraftFrame20261127: Source selected principal XZ circular draft reading"]
  A11-DualDraftRead20261127 --> A11-DualDraftFrame20261127
  A12-ColdCliParity20261127["A12-ColdCliParity20261127: Exact measured SOLIDWORKS cold read SDK/CLI parity"]
  A11-RimFilletRead20261127["A11-RimFilletRead20261127: Bounded constant top circular rim fillet reading"]
  A05c-FusionOffsetReader20261127["A05c-FusionOffsetReader20261127: Bounded signed offset circular SDK and CLI reader"]
  QueueEarlyRegression20261201["QueueEarlyRegression20261201: Catch recurring queue regressions on PRs and shorten Linux shard workloads"]
  A16-ConversionContracts20261202["A16-ConversionContracts20261202: Run serialization and conversion compatibility before queue enrollment"]
  QueueScannerConcurrency20261203["QueueScannerConcurrency20261203: Start independent queue security scans alongside test planning"]
  CodeQualityRuntime20261203["CodeQualityRuntime20261203: Repair confirmed scene probe and optimized verification failures"]
  SbomCliQueue20261203["SbomCliQueue20261203: Repair locked CycloneDX command compatibility before queue enrollment"]
  CheckovQueue20261203["CheckovQueue20261203: Integrate the Checkov dependency update after accepted SBOM repair"]
  SbomCliQueue20261203 --> CheckovQueue20261203
  PrQueueTimingProbe20261203["PrQueueTimingProbe20261203: Measure unchanged PR CI and merge-queue paths after native shard expansion"]
  NativeQueueFanout20261203["NativeQueueFanout20261203: Shorten native queue work through eight-way exact-once sharding"]
  ReviewerAdaptivePriority["ReviewerAdaptivePriority: Prioritize coherent important code within adaptive review budgets"]
  OfflinePartCorpusReplay["OfflinePartCorpusReplay: Offline replay delivery"]
  A03 --> OfflinePartCorpusReplay
  OfflinePartReplayDecode["OfflinePartReplayDecode: Offline replay"]
  A03 --> OfflinePartReplayDecode
  OfflineSemanticInventory["OfflineSemanticInventory: Gap inventory"]
  OfflinePartReplayDecode --> OfflineSemanticInventory
  SolidWorksNativeSemanticRepair["SolidWorksNativeSemanticRepair: Repair native feature and sketch semantic verification"]
  A14 --> SolidWorksNativeSemanticRepair
  SolidWorksResidentReader["SolidWorksResidentReader: Keep one reader process for the complete decode session"]
  A14 --> SolidWorksResidentReader
  SolidWorksSerialTen["SolidWorksSerialTen: Ten serial reader writer native research runs"]
  A14 --> SolidWorksSerialTen
  SolidWorksCatalogueResident["SolidWorksCatalogueResident: Share the resident reader across automatic SOLIDWORKS catalogue workers"]
  A14 --> SolidWorksCatalogueResident
  SolidWorksResidentReader --> SolidWorksCatalogueResident
  SolidWorksNativeSemanticRepair --> SolidWorksCatalogueResident
  SavedEditReaderRepair["SavedEditReaderRepair: Repair native saved blind prism reader"]
  A14 --> SavedEditReaderRepair
  DecodingResearchCi["DecodingResearchCi: Research artifact checks with full candidate acceptance"]
  CadCampaign20261204["CadCampaign20261204: Multi-family SOLIDWORKS and Fusion deterministic decoding campaign"]
  A14 --> CadCampaign20261204
  CadCampaignFusionBuilders["CadCampaignFusionBuilders: Eight selected Fusion capture builders and verifiers"]
  A14 --> CadCampaignFusionBuilders
  CadCampaignReferenceBuilders["CadCampaignReferenceBuilders: Sixteen selected SOLIDWORKS reference and plane capture builders"]
  A14 --> CadCampaignReferenceBuilders
  A08-NativePendingContention["A08-NativePendingContention: Retain pending native work during sqlite contention"]
  PR491ConflictRepair["PR491ConflictRepair: Integrate reserved recipe status planning with main"]
  A08 --> PR491ConflictRepair
  PR472ConflictRepair["PR472ConflictRepair: Integrate selected extrusion dimension with current main"]
  A04 --> PR472ConflictRepair
  SolidWorksDesktopReaderWriterBatch["SolidWorksDesktopReaderWriterBatch: Batch native builds and fresh reopens"]
  SolidWorksResidentReader --> SolidWorksDesktopReaderWriterBatch
  DecodingPrCodeql["DecodingPrCodeql: Selective CodeQL scanning for decoding pull requests"]
  DecodingResearchCi --> DecodingPrCodeql
  A08c-MoveBody["A08c-MoveBody: Move"]
  A10-CatalogueGapReplay["A10-CatalogueGapReplay: Group SOLIDWORKS reader gaps for Codex and offline replay"]
  A10 --> A10-CatalogueGapReplay
  A08-FinalProgrammeCandidate --> A10-CatalogueGapReplay
  A04-MidplaneTermination["A04-MidplaneTermination: Preserve midplane reader intent"]
  A04 --> A04-MidplaneTermination
  A08-ProgrammeRecoveryComposition["A08-ProgrammeRecoveryComposition: Integrate checkpoint-safe programme recovery"]
  A03 --> A08-ProgrammeRecoveryComposition
  A08-FinalProgrammeCandidate["A08-FinalProgrammeCandidate: Compose final explicitly rooted programme runtime"]
  A03 --> A08-FinalProgrammeCandidate
  A08-ProgrammeRecoveryComposition --> A08-FinalProgrammeCandidate
  A08-CATALOGUE-FAILURE-CACHE["A08-CATALOGUE-FAILURE-CACHE: Cache unresolved catalogue stages and batch sealed decode replay"]
  A03 --> A08-CATALOGUE-FAILURE-CACHE
  A08-DecoderRootCauses["A08-DecoderRootCauses: Repair fabricated chamfer termination metadata"]
  A08-FinalProgrammeCandidate --> A08-DecoderRootCauses
  A08-SimpleHoleDecoder["A08-SimpleHoleDecoder: Investigate preserved simple-hole decoder findings"]
  A08-DecoderRootCauses --> A08-SimpleHoleDecoder
  A08c-MoveBodyDecode["A08c-MoveBodyDecode: Recover exact rounded metric move coordinate binding"]
  A08-RemainingResearch["A08-RemainingResearch: Consolidate remaining SOLIDWORKS research deliveries"]
  A08 --> A08-RemainingResearch
  A08-CapturePriority["A08-CapturePriority: Keep native evidence capture ahead of AI repairs"]
  A08-RemainingResearch --> A08-CapturePriority
  A08-ReaderRecovery["A08-ReaderRecovery: Recover bounded native reports and route reader tooling failures"]
  A08-CapturePriority --> A08-ReaderRecovery
  A08-SharedRepairWait["A08-SharedRepairWait: Wait for shared repair state instead of failing independent capture"]
  A08-ReaderRecovery --> A08-SharedRepairWait
  A08-ResearchInvestigator["A08-ResearchInvestigator: Persistent typed tool research investigator"]
  A08-SharedRepairWait --> A08-ResearchInvestigator
  A08-LocalLoaderEvidence["A08-LocalLoaderEvidence: Local authenticated loader capability"]
  A08-InvestigatorLoader["A08-InvestigatorLoader: Authenticated investigator loader query integration"]
  A08-ResearchInvestigator --> A08-InvestigatorLoader
  A08-LocalLoaderEvidence --> A08-InvestigatorLoader
  A08-RetainedOwnerOperator["A08-RetainedOwnerOperator: Read only retained investigator owner evidence"]
  A08-InvestigatorLoader --> A08-RetainedOwnerOperator
  A08-InvestigatorLifecycle["A08-InvestigatorLifecycle: Durable investigator progress and checked objective admission"]
  A08-RetainedOwnerOperator --> A08-InvestigatorLifecycle
  A08-OwnedAttachRecovery["A08-OwnedAttachRecovery: Owned attachment recovery"]
  A08 --> A08-OwnedAttachRecovery
  A08-StartupRetryProfile["A08-StartupRetryProfile: Startup retry policy and profile"]
  A08 --> A08-StartupRetryProfile
  A08c-OwnerTrace["A08c-OwnerTrace: Bounded local serializer owner tracing"]
  A08c-CircleDriving["A08c-CircleDriving: Exact fractional circle authoring"]
  A08 --> A08c-CircleDriving
  B13-SW-COMBINED-PIN-20261210["B13-SW-COMBINED-PIN-20261210: Combined shutdown and circle capture deployment"]
  A03 --> B13-SW-COMBINED-PIN-20261210
  A08 --> B13-SW-COMBINED-PIN-20261210
  CaptureQueue20261209["CaptureQueue20261209: Sustain SOLIDWORKS capture with owned shutdown recovery"]
  A03 --> CaptureQueue20261209
  A08 --> CaptureQueue20261209
  B13-SW-GUARD-RESTORE-20261210["B13-SW-GUARD-RESTORE-20261210: Restore combined capture guard around live Run07"]
  B13 --> B13-SW-GUARD-RESTORE-20261210
  A08c-SketchIdentityCorrelation["A08c-SketchIdentityCorrelation: Offline sketch correlation"]
  A08c-SketchIdentityInventory --> A08c-SketchIdentityCorrelation
  A08c-NativeSketchOwnerScope["A08c-NativeSketchOwnerScope: Direct native sketch owner-feature metadata"]
  A08c-SketchCreationOrder --> A08c-NativeSketchOwnerScope
  A08c-SketchCreationOrder["A08c-SketchCreationOrder: Independent sketch creation-order authoring controls"]
  A08c-SketchIdentityInventory --> A08c-SketchCreationOrder
  A08c-SketchIdentityInventory["A08c-SketchIdentityInventory: Retained discovery native sketch identity inventory"]
  A08 --> A08c-SketchIdentityInventory
```

Source gates and detailed child prerequisites remain binding.
