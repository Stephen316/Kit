# SOLIDWORKS implementation audit

Inspected revision: `218701b09e38ac8832d59273a0183dc17b3a5c55`; catalogue SHA-256: `4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1`. 55 subfeatures across 6 families. Static inspection only; no tests or CAD.

## Revision and policy discrepancy

- Snapshot and policy conflict: the live main and pinned snapshot 218701b contain a bounded part writer (src/convert/adapters/solidworks/Core/Writing/SldprtWriter.py::SldprtWriter and EmitNativeMut.py::EmitNativeMut), and snapshot AGENTS.md lines 250-256 and matrix claim it exists. The delegated instruction and current thread workspace AGENTS.md instead say writer removed and SOLIDWORKS read-only. Their revisions differ: workspace 4b730a8ff92f2a63dfdf3c16566d835b79c04835 has no catalogue or these source paths. Do not treat snapshot writer or PR writer proposals as authorized current support; resolve revision/policy discrepancy before reliance.
- SupportMatrix.md explicitly audits 1619f00bf532caad262d1557bd69281179e5c497 and is stale against inspected 218701b; its claims are reproduced as claims, not accepted facts.
- PR #236 gh pr diff failed: GitHub reported diff exceeds 300 files. Used paginated pull-files API selected patches and PR metadata; full change was not reviewed.
- Keyword and targeted source inspection cannot prove every absent behavior absent. Not-found and unverified are limited to inspected paths; per-feature acceptance, CI, review and binary behavior were not established.
- PR #619 and #626 are stacked; their diffs are against their stated non-main bases. None of the six open PRs are merged support merely because code is proposed.

## Shared evidence and proposed work

- **PR #200** (2512755540a6, open): Bounded selected sheet-metal configuration master reference walk, not general configuration semantics. Evidence: PR #200 diff: src/convert/adapters/solidworks/Archive/Config/SheetMetal/ReadCfgMaster.py::ReadCfgMaster; Documentation/Changes/Solidworks/Archive/SolidworksConfigMasterBridge.md.
- **PR #232** (201db51ab16b, open): Opt-in active configuration 0 stored part appearance; not physical material assignment, density or effective body/face appearance. Evidence: PR #232 diff: src/convert/adapters/solidworks/Archive/Config/Material/ReadPartVisual.py::ReadPartVisual and Core/Properties/ReadPartLook.py::ReadPartLook, WithPartLook; Documentation/Changes/Solidworks/Inspection/Parts/SolidworksStoredPartAppearance.md.
- **PR #236** (7c8d6759274e, open): Proposes receipt-gated rigid nested assembly publication and readback of ordered occurrences/configuration; rejects mates and suppressed/flexible components. Writer proposal conflicts with current read-only instruction and is not present-day support. Evidence: PR #236 metadata and paginated changed-file patch src/convert/adapters/solidworks/Archive/Construction/Assembly/Config/MakeAsmConfig.py::MakeAsmConfig; Documentation/Changes/Solidworks/Construction/Assembly/SolidworksRigidNestedAssemblyWriting.md.
- **PR #258** (8ca1b7a0fe44, open): Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction. Evidence: PR #258 diff: src/convert/adapters/solidworks/Archive/Construction/Part/Equations/BindWidthMut.py::BindWidthMut and PlanWidthDepth.py::PlanWidthDepth; Documentation/Changes/Solidworks/Construction/SolidworksMeasuredWidthDepth.md.
- **PR #619** (17425458e52e, open): Recognizes version 19000 empty file owner with null cut-list pointer; stacked on #612, does not prove populated or linked properties. Evidence: PR #619 diff: src/convert/adapters/solidworks/Archive/Properties/CheckEmptyProps.py::CheckEmptyProps; Documentation/Changes/Solidworks/Inspection/Properties/SolidworksSketchOnlyPropertyOwners.md.
- **PR #626** (1a5e1e198848, open): Allows bounded empty property owner validation for centered rectangular cuts via typed equation walk; stacked on #619, not general equation/property coverage. Evidence: PR #626 diff: src/convert/adapters/solidworks/Core/Properties/CheckTextOwner.py::CheckTextOwner, CheckCutOwner; Documentation/Changes/Solidworks/Inspection/Properties/SolidworksCutEquationOwners.md.

Matrix source for each entry: `Documentation/Reference/Operations/SupportMatrix.md#file-types-versions-and-feature-boundaries`. It is a family-level, historically pinned claim, not evidence that an individual subfeature is accepted. No current writer support is claimed; see discrepancy above.

## Document foundations (family:document)

### family:document:part-document — Part document

- **Reader/decoder:** Part entry decodes selected native configuration, timeline, sketches and source provenance; opaque definitions remain. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::ReadAction, ReadNativePart, NativePartModel`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** #258 — Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction.
- **Gap:** Part admission and full semantic coverage, owner fidelity and all option combinations remain unqualified.

### family:document:assembly-document — Assembly document

- **Reader/decoder:** Assembly branch builds definitions, occurrences, placements and mate-related records. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::ReadAction, AsmDoc, AsmInstances`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** #236 — Proposes receipt-gated rigid nested assembly publication and readback of ordered occurrences/configuration; rejects mates and suppressed/flexible components. Writer proposal conflicts with current read-only instruction and is not present-day support.
- **Gap:** Native semantics and editable assembly conversion remain incomplete.

### family:document:drawing-document — Drawing document

- **Reader/decoder:** Drawing stream recognition is used to reject drawing content rather than decode a drawing. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Implement drawing reader and supported format registration; general native drawing writer/acceptance remain absent.

### family:document:document-units — Document units

- **Reader/decoder:** Reads linear display unit mm or inch and optional decimal places from information XML; neutral part units are millimetres. Evidence: `src/convert/adapters/solidworks/Core/ParseDisplay.py::ParseDisplay`; `src/convert/adapters/solidworks/Core/Adapter.py::ReadNativePart`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Other unit dimensions, display formats and precision are unqualified; not full document unit settings.

### family:document:origin-and-primary-planes — Origin and primary planes

- **Reader/decoder:** Projects recognised plane frames and native provenance; timeline attempts origin binding. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::Planes, Timeline`; `src/convert/adapters/solidworks/Resolved/PrincipalDatum.py::ReadPrincipal`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Complete original ownership, arbitrary plane definitions and editability across documents unverified.

### family:document:document-tolerances — Document tolerances

- **Reader/decoder:** Walks bounded tolerance presentation/frame structure and skips values. Evidence: `src/convert/adapters/solidworks/Config/Tolerance.py::ReadTolFrame, ReadTolData`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** No demonstrated portable document-tolerance semantics; distinguish geometric solver tolerances.

### family:document:persistent-identity — Persistent identity

- **Reader/decoder:** Retains source hash, container file_id and derived neutral IDs from native IDs. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::ReadNativePart, FeatureId, ConfigId`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Persistent identity across vendor saves and cross-configuration ownership unverified.

### family:document:document-properties — Document properties

- **Reader/decoder:** Reads qualified part summary and custom XML properties and attaches metadata. Evidence: `src/convert/adapters/solidworks/Core/Properties/ReadPartText.py::ReadPartText`; `src/convert/adapters/solidworks/Core/Properties/ReadCoreProps.py::ReadCoreProps`; `src/convert/adapters/solidworks/Core/Properties/ApplyPartText.py::ApplyPartText`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix SOLIDWORKS row claims part/assembly interpretation; no drawing in file types. Bounded part output and SOLIDWORKS-to-SOLIDWORKS B at its older revision.
- **Open PRs:** #619 — Recognizes version 19000 empty file owner with null cut-list pointer; stacked on #612, does not prove populated or linked properties. #626 — Allows bounded empty property owner validation for centered rectangular cuts via typed equation walk; stacked on #619, not general equation/property coverage.
- **Gap:** Advanced, nonliteral, other versions and assembly/drawing properties unqualified.

## History and execution state (family:state)

### family:state:feature-order — Feature order

- **Reader/decoder:** Enumerates decoded model features into ordered feature timeline. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::Timeline`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Feature ordering for all native history and configuration states remains unverified.

### family:state:suppression — Suppression

- **Reader/decoder:** Assembly occurrence suppression is projected; feature Timeline does not set a native suppressed state. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::AsmInstances, Timeline`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** #236 — Proposes receipt-gated rigid nested assembly publication and readback of ordered occurrences/configuration; rejects mates and suppressed/flexible components. Writer proposal conflicts with current read-only instruction and is not present-day support.
- **Gap:** Feature suppression and suppression per configuration need a proven native owner.

### family:state:rollback — Rollback

- **Reader/decoder:** No rollback state decoder found in inspected production paths. No specific decoder identified by the inspected paths; unverified rather than proven absent.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** History bar position, rolled-back objects and restoration behavior unverified.

### family:state:frozen-features — Frozen features

- **Reader/decoder:** Bounded common feature walker validates an observed editable-state byte but does not project frozen-feature semantics. Evidence: `src/convert/adapters/solidworks/Config/FeatureBase.py::ReadFeatBase`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Freeze bar and feature freeze state unverified.

### family:state:rebuild-state — Rebuild state

- **Reader/decoder:** No general native rebuild-state decoder found in inspected production paths. No specific decoder identified by the inspected paths; unverified rather than proven absent.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Dirty/rebuild flags and their configuration ownership unverified.

### family:state:feature-errors-and-warnings — Feature errors and warnings

- **Reader/decoder:** Exposes adapter unresolved-record and failed component-decode diagnostics; these are reader diagnostics, not vendor feature errors. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::ReadNativePart, AsmDocuments`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Recover vendor feature-specific errors and warnings and distinguish from parser diagnostics.

### family:state:parent-child-dependencies — Parent child dependencies

- **Reader/decoder:** Projects recognised previous feature, operation and sketch-plane dependencies and resolved equation references. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::TimelineInputs, Timeline`; `src/convert/adapters/solidworks/Core/EquationLinks.py::EquationLinks`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** #258 — Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction.
- **Gap:** Only dependencies found and ordered by the reader are retained; full cross-feature/configuration graph unverified.

### family:state:feature-folders — Feature folders

- **Reader/decoder:** Bounded resolved folder parser reads named folder identity and guarded suffix. Evidence: `src/convert/adapters/solidworks/Resolved/FolderNode.py::ReadFolder, FolderNode`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary and opaque-native caveat, not per-state qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** General feature-folder membership, order and configuration behavior unverified; body folder is not proof.

## Configurations and equations (family:configuration)

### family:configuration:configuration — Configuration

- **Reader/decoder:** Lists native configuration ids/names and selects an available resolved lane; bounded config graph used by property checks. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::NativePartModel, Configurations`; `src/convert/adapters/solidworks/Archive/Config/ReadPartConfig.py::ReadPartConfig`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** #200 — Bounded selected sheet-metal configuration master reference walk, not general configuration semantics. #236 — Proposes receipt-gated rigid nested assembly publication and readback of ordered occurrences/configuration; rejects mates and suppressed/flexible components. Writer proposal conflicts with current read-only instruction and is not present-day support.
- **Gap:** General configuration state, relationships, per-configuration complete models and writable round-trip unqualified.

### family:configuration:derived-configuration — Derived configuration

- **Reader/decoder:** Projects name, active flag and native configuration identifiers. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::Configurations`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Derived parent relationship and inherited/overridden state are not projected by this function.

### family:configuration:design-table — Design table

- **Reader/decoder:** Walks document presentation table definitions, not an embedded design table workbook. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Workbook, formulas, configuration bindings and updates unverified.

### family:configuration:configuration-table — Configuration table

- **Reader/decoder:** Walks table presentation defaults; no table rows or configuration associations returned. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Configuration table contents and semantics unverified.

### family:configuration:global-variable — Global variable

- **Reader/decoder:** Scans matching native equation strings and projects non-dimension left-hand sides as parameters, with limited evaluation. Evidence: `src/convert/adapters/solidworks/Core/Native.py::ParseNative`; `src/convert/adapters/solidworks/Core/Adapter.py::ApplyNativeMut, NativeEquation`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** #258 — Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction.
- **Gap:** Expressions, units, cycles and all ownership cases not generally proven; unsupported expressions may remain strings.

### family:configuration:equation — Equation

- **Reader/decoder:** Parses recognised equation strings, records source and dependencies, and applies resolved target expressions. Evidence: `src/convert/adapters/solidworks/Core/Native.py::ParseNative`; `src/convert/adapters/solidworks/Core/Adapter.py::ApplyNativeMut, NativeEquation`; `src/convert/adapters/solidworks/Core/EquationLinks.py::EquationData, EquationLinks`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** #258 — Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction. #626 — Allows bounded empty property owner validation for centered rectangular cuts via typed equation walk; stacked on #619, not general equation/property coverage.
- **Gap:** Scanning is not complete typed equation coverage; ambiguous or unresolved targets/references need recovery.

### family:configuration:dimension-link — Dimension link

- **Reader/decoder:** Resolves matching feature/dimension names into parameter targets and reports unresolved or ambiguous targets. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::Parameters, ApplyNativeMut`; `src/convert/adapters/solidworks/Core/EquationTarget.py::ResolveTarget`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** #258 — Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction.
- **Gap:** All dimension-link variants, cross-document ownership and cycle handling unverified.

### family:configuration:configuration-specific-parameter — Configuration specific parameter

- **Reader/decoder:** Parameters are projected from the selected configuration model; equation evidence includes configuration id. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::NativePartModel, Parameters, ApplyNativeMut`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** #258 — Proposes a receipt-gated rectangle boss depth = width/2 link and corresponding strict readback; not general equation or global-variable support. Writer proposal conflicts with current read-only instruction.
- **Gap:** Complete multi-configuration parameter variation and override semantics unverified.

### family:configuration:configuration-specific-suppression — Configuration specific suppression

- **Reader/decoder:** Assembly occurrences carry their decoded configuration name/id and suppressed flag. Evidence: `src/convert/adapters/solidworks/Core/Adapter.py::AsmInstances`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** #236 — Proposes receipt-gated rigid nested assembly publication and readback of ordered occurrences/configuration; rejects mates and suppressed/flexible components. Writer proposal conflicts with current read-only instruction and is not present-day support.
- **Gap:** Feature suppression state for every configuration and inherited overrides remain unverified.

### family:configuration:design-study — Design study

- **Reader/decoder:** No SOLIDWORKS design study decoder found in inspected production paths. No specific decoder identified by the inspected paths; unverified rather than proven absent.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide part/assembly read boundary; configurations are assigned to B06/B07 broader work, not per-subfeature support.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Study scenarios, variables, constraints, objectives and output state unverified.

## Materials and document data (family:properties)

### family:properties:part-material — Part material

- **Reader/decoder:** Bounded root walker locates the material boundary; this is not a physical material assignment decoder. Evidence: `src/convert/adapters/solidworks/Config/RootFields.py::FindMaterial`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** #232 — Opt-in active configuration 0 stored part appearance; not physical material assignment, density or effective body/face appearance.
- **Gap:** Material database identity, assignments and physical properties unverified.

### family:properties:body-material — Body material

- **Reader/decoder:** No body material assignment decoder found in inspected production paths. No specific decoder identified by the inspected paths; unverified rather than proven absent.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** #232 — Opt-in active configuration 0 stored part appearance; not physical material assignment, density or effective body/face appearance.
- **Gap:** Effective body-level material and physical semantics unverified; appearance is not material assignment.

### family:properties:density — Density

- **Reader/decoder:** Computes geometric volume and centroid from supported planar B-rep; it does not read density. Evidence: `src/convert/adapters/solidworks/Core/Partition/PartMass.py::ReadPartMass`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Source density, units, evaluated vs cached density and mass calculation need a material decoder.

### family:properties:mass-override — Mass override

- **Reader/decoder:** Computes supported geometric volume and centroid; does not decode mass overrides. Evidence: `src/convert/adapters/solidworks/Core/Partition/PartMass.py::ReadPartMass`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Source mass/centre/inertia override flags, values and configuration scopes unverified.

### family:properties:custom-property — Custom property

- **Reader/decoder:** Qualified part file-level literal, unlinked text is attached as metadata. Evidence: `src/convert/adapters/solidworks/Core/Properties/ReadCustomProps.py::ReadCustomProps`; `src/convert/adapters/solidworks/Core/Properties/ReadLiteralProp.py::ReadLiteralProp`; `src/convert/adapters/solidworks/Core/Properties/ApplyPartText.py::ApplyPartText`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** #619 — Recognizes version 19000 empty file owner with null cut-list pointer; stacked on #612, does not prove populated or linked properties. #626 — Allows bounded empty property owner validation for centered rectangular cuts via typed equation walk; stacked on #619, not general equation/property coverage.
- **Gap:** Typed, evaluated, linked, nonliteral and advanced owners not generally supported.

### family:properties:configuration-property — Configuration property

- **Reader/decoder:** Reads qualified XML per native configuration owner and attaches literal strings. Evidence: `src/convert/adapters/solidworks/Core/Properties/ReadConfigProps.py::ReadConfigProps`; `src/convert/adapters/solidworks/Core/Properties/ReadPropOwners.py::ReadPropOwners`; `src/convert/adapters/solidworks/Core/Properties/ApplyPartText.py::ApplyPartText`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** #619 — Recognizes version 19000 empty file owner with null cut-list pointer; stacked on #612, does not prove populated or linked properties. #626 — Allows bounded empty property owner validation for centered rectangular cuts via typed equation walk; stacked on #619, not general equation/property coverage.
- **Gap:** Owner validation requires one ordinary concrete configuration; multi-configuration and advanced values remain unqualified.

### family:properties:linked-property — Linked property

- **Reader/decoder:** Reader explicitly requires unlinked, nonequation literal text and matching evaluated value. Evidence: `src/convert/adapters/solidworks/Core/Properties/ReadLiteralProp.py::ReadLiteralProp`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Resolve links, evaluation context and cross-owner dependencies; current path rejects links.

### family:properties:attribute — Attribute

- **Reader/decoder:** No general SOLIDWORKS user attribute decoder found in inspected production paths. No specific decoder identified by the inspected paths; unverified rather than proven absent.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Attribute definition, attachment owner, types and persistence unverified; native metadata is not proof.

### family:properties:sensor — Sensor

- **Reader/decoder:** No SOLIDWORKS sensor decoder found in inspected production paths. No specific decoder identified by the inspected paths; unverified rather than proven absent.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix gives a family-wide opaque-native read caveat, not per-property support or qualification.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Sensor definitions, thresholds, dependencies and results unverified.

## Drawing document and sheets (family:drawing)

### family:drawing:drawing-sheet — Drawing sheet

- **Reader/decoder:** Drawing container is recognized for explicit rejection. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Sheet identity, model references and content need a drawing decoder.

### family:drawing:sheet-format — Sheet format

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Sheet-format ownership and external references need a drawing decoder.

### family:drawing:sheet-size — Sheet size

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Sheet width, height, paper formats and units unverified.

### family:drawing:sheet-scale — Sheet scale

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Sheet scale numerator, denominator and view inheritance unverified.

### family:drawing:projection-convention — Projection convention

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Projection convention and view relationships unverified.

### family:drawing:sheet-properties — Sheet properties

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Sheet property owners and evaluated/linked values unverified.

### family:drawing:layers — Layers

- **Reader/decoder:** Drawing content is unsupported; part table-style walker requires no layer. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`; `src/convert/adapters/solidworks/Config/Tables.py::ReadTableBase`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Drawing layer definitions, object membership and display attributes unverified.

### family:drawing:drawing-blocks — Drawing blocks

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Block definitions, instances, transforms and references unverified.

### family:drawing:detached-drawing — Detached drawing

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Detached state, cached view semantics and external references unverified.

### family:drawing:detailing-mode — Detailing mode

- **Reader/decoder:** Drawing content is explicitly unsupported. Evidence: `src/convert/adapters/solidworks/Container/Format.py::DrawingStream, UnsupportedDoc`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix lists only SLDPRT and SLDASM; drawings remain broader B06/B07 work and no drawing read/write claim is made.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** Detailing mode, cached data and reference resolution unverified.

## Drawing and model tables (family:tables)

### family:tables:bill-of-materials — Bill of materials

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** BOM rows, model/component associations, configurations and numbering are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:hole-table — Hole table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** hole coordinates, tags, model associations and units are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:revision-table — Revision table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** revision rows, symbols and history are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:general-table — General table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** rows, columns, values, formulas and formatting are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:weldment-cut-list-table — Weldment cut list table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** cut-list associations, grouping and values are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:bend-table — Bend table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** bend rows, bend identities and units are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:punch-table — Punch table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** punch rows, identities and units are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:weld-table — Weld table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** weld records and model associations are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:title-block-table — Title block table

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** title-block fields, sheet bindings and linked properties are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.

### family:tables:design-table-display — Design table display

- **Reader/decoder:** The bounded part presentation walker consumes generic table-style definitions; it does not return table instances or rows. Evidence: `src/convert/adapters/solidworks/Config/Tables.py::ReadTableDefs, ReadTableBase`; `src/convert/adapters/solidworks/Config/Presentation.py::ReadSavedDetail`.
- **Writer:** Current task instruction and workspace AGENTS.md specify SOLIDWORKS read-only and writer removed; see revision discrepancy. No feature-level native writing is asserted.
- **Matrix:** Matrix provides no per-table claim; drawings are broader B06/B07 work and not listed as supported file types.
- **Open PRs:** No directly applicable change identified among the six requested PRs.
- **Gap:** design-table display, embedded workbook and configuration associations are unverified; drawing content itself is rejected by src/convert/adapters/solidworks/Container/Format.py::UnsupportedDoc.
