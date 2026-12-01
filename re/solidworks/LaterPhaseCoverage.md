# Later-phase offline coverage

This audit follows the plan on PR #296. It measures the checked-in reader and
conversion gates, not complete CAD support. No SOLIDWORKS, Fusion, FreeCAD or
CATIA application was used. No schema or adapter behavior changed.

## Inventory and coverage

On base `1619f00bf`, the case-sensitive tracked-file inventory
(`git ls-files -z '*.SLDASM' '*.SLDDRW' '*.SLDPRT'`, counted by suffix with
NUL delimiters) returned:

```text
{'SLDASM': 6, 'SLDPRT': 322}
```

No tracked uppercase `.SLDDRW` matched. The assemblies are all from the
`Single Turbo Dual Overhead Cam V8 - KDP - 2024` example family. Part counts
include controls, variations and other research cases; they are not coverage
counts or proof of independent holdouts.

| Phase | Offline decode and interchange | Offline convert | Compared with FreeCAD / CATIA |
| --- | --- | --- | --- |
| Compound parts | `Piston Ring KF.SLDPRT` exposes one body, a timeline of 28 entries, sketches, parameters and native payloads. This is a dependent-feature example, not a qualified multibody case. The interchange model has bodies, feature references and B-rep payloads. | The tested part refused JSON, FCStd and CATPart export at the native-feature gate; no general patterns, mirrors or multibody conversion follows from the decode. | FreeCAD: `ambiguous`; CATIA: `different`. B-rep and retained payloads are outside graph qualification. |
| Document state | `CircularProperties.SLDPRT` exposes active `modeled default`, distinct document and configuration text properties, and no material records. Interchange has configurations, overrides, suppression, metadata and materials; presence of these types is not a measurement of import or write support. | JSON, FCStd and CATPart export hit the native-feature gate. FreeCAD's format table marks configurations target-unsupported; a CATIA carrier is not proof of native state publication. | FreeCAD: `ambiguous`; CATIA: `different`. Configuration/material records can enter the graph; metadata and unclassified extension fields are not semantic parity evidence. |
| Assemblies | `Cylinder Head Assy 1.SLDASM` exposes 12 definitions, 5 component documents, 119 instances, 480 mate entities and 240 mates. The interchange assembly also models transforms, mate groups and component references. Counts do not establish complete resolution or solver behavior. | JSON, FCStd and CATProduct refused at the native-feature gate for this fixture. `.SLDASM` is a recognized source suffix, not a writer suffix. FreeCAD and CATIA have assembly routes, which does not establish this source is accepted. | Both attempts: `comparison JSON exceeds its structural limit`. Even for a smaller input, the graph marks assembly as a domain requiring independent comparison. |
| Drawings / compatibility | No matching fixture or SOLIDWORKS drawing reader in `kit formats`. A synthetic empty file with that suffix failed dispatch; it is not a drawing fixture. The generic interchange document has no drawing sheet/view model. | No SOLIDWORKS drawing route established. A reader/writer extension list does not establish vendor-version support. | No drawing document to compare and no drawing domain in the semantic graph. |

## Reproduce the boundary

Run `kit formats`, then `kit decode SOURCE -o inspection.json` and
`kit convert SOURCE TARGET --json` with the samples and target suffixes above.
Use `kit decode SOURCE --configuration 'modeled default'` on the property
fixture to inspect the two property scopes. The existing SDK integration
records the authored property values in
[LiteralTextTests.py](../../tests/Convert/Solidworks/Properties/LiteralTextTests.py);
the new process-level check pins the same distinct revision values through
the CLI decode envelope for its sole active configuration. This does not verify switching to a non-active native configuration. A separate saved neutral JSON control contains distinct active and inactive variants; its process check verifies that --configuration switches the active identity without changing the input. The native multi-configuration capture in the backlog remains open.

Representative refusal messages (verbatim):

```text
NativeFeature records are not conversion-ready; use kit decode or kit research for inspection
no writer supports the destination suffix; use --to FORMAT
no reader recognizes the source
comparison JSON exceeds its structural limit
```

For the comparison probes, decode the committed
`re/FreeCad/Verification/AliasEqual.FCStd` and
`re/catia/examples/.CATPart/Bolt_M5x40.CATPart` alongside the SOLIDWORKS
inputs. Extract the `document` object from each decode envelope as a separate
JSON file, hash those exact bytes, and pass them through
`SemanticComparison.document_input` and `compare_documents` (or the script's
hash-pinned CLI). The diagnostic run used declared millimetres for both
inputs, zero absolute tolerance for each quantity, and the default
candidate budget. These are unrelated controls, not matched or newly
converted models. The outcomes above exercise ingestion and show the
boundary; they do not establish discrepancies between equivalent designs.
All returned reports stated `native_acceptance: not_established`.

`SemanticGraph.py` walks selected records such as configurations, bodies,
materials and feature references. It explicitly leaves assembly, B-rep,
payloads, diagnostics and metadata to independent checks. Assembly graph,
property scopes and drawing associativity need their own oracle checks even
if a narrower graph match reports equality. The [capture backlog](CaptureBacklog.md)
lists the controls needed before expanding any support claim.

## Review repair ownership

Task `LaterPhaseAuditRepair`; owner jdharcourt, original delivery author usehoplite; T3 Code Codex session `d4a0abca-0c36-4016-86a6-6e5046edcfe1`, gpt-6.1-sol high, provider OpenAI. Branch `hoplite/tegea-f1d4ae13--later-phases`, delivery PR #383. Scope: make the CLI selection evidence distinguishable and retain deterministic comparison commands, pins and reports. Dependencies: committed controls and the existing semantic comparison pipeline; native multi-configuration capture remains a separate prerequisite for native selection qualification. Status: active. Exit: process verification and reproducible revision-bound comparison evidence, followed by current-head checks and review. Native project synchronization is unavailable. No CAD application acceptance is claimed.

## Retained comparison replay

The replay at production revision `6c77c8065381dae493460a1d843ec4c304589198` decoded five committed native inputs in separate CLI processes. The [receipt](LaterPhaseEvidence/Receipt.json) pins each original file, the exact extracted document bytes, the production and automation Git trees, the runtime, all commands and the five zero tolerances. The six linked reports retain both graph results and structural refusals. Compound and property-state comparisons remain ambiguous against the FreeCAD control and different against the unrelated CATIA control; both assembly comparisons retain the structural-limit refusal. These are ingestion observations, not equivalent-design comparisons or native acceptance.

To reproduce, use the pinned revision and locked Python environment, choose a fresh output directory, and run each receipt decode command with that directory substituted for `/tmp/Kit383AuditEvidence`. Extract each envelope document with `json.dumps(envelope["document"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()` and verify its recorded SHA-256. Write the recorded tolerances as sorted compact JSON, verify that digest, and run each comparison command from its linked report with the same path substitution. Preserve exit `3` for ambiguity, exit `2` for different graphs and exit `1` plus stderr for refusal; none denotes native qualification.

At repair source `136b82fba4694f32760c5bcc598c1f6e6831a3c3`, both CLI cases passed in 6.24 seconds. The [process receipt](LaterPhaseEvidence/ProcessReceipt.json) binds the exact test blob, the ignored-selection negative control and static checks. Native multi-configuration selection remains unverified; the new positive switch uses a declared neutral JSON control rather than claiming a native capture.
