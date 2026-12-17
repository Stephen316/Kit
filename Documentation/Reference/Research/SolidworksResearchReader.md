# Decode pinned SOLIDWORKS research inputs

## Purpose

Use this command to inspect a pinned SLDPRT through the existing SDK reader.
It writes the existing `CadDocument` JSON and a separate research receipt.
Use the [step register](AutomationSteps.md) for current implementation and qualification status.
For bounded saved-file owners and unresolved semantics, see the [structure reference](SolidworksSavedFileStructure.md) and [missing-field inventory](SolidworksMissingFieldInventory.md).

The command preserves what the reader returns.
It does not establish complete portable semantics, fix mappings or qualify a native conversion.
It never launches CAD applications or models.

## Before you start

Use Python 3.11 or later, Git and a complete repository checkout containing the pinned corpus commit.
Install the locked environment with `uv sync --frozen --no-default-groups`.
The command imports this checkout's `src/` tree explicitly.
No CAD installation, model credential or network connection is required after setup.

Run from the repository root.
Choose an unused output directory outside the input corpus.
The example path `/tmp/KitReadExample` is user-selected and must not already exist.

## Procedure

1. Select an SLDPRT path from [the corpus manifest](../../../re/automation/Corpus.json).
2. Decode its committed bytes:

   ```shell
   uv run --frozen python re/automation/SolidworksReader.py --asset re/solidworks/examples/.SLDPRT/example.SLDPRT --output /tmp/KitReadExample
   ```

3. Inspect `receipt.json` before using `document.json` in further research.
4. Keep unresolved entries and independent source requirements with the document.

Use `--configuration NAME` to select an existing configuration.
The name has a 256-character limit.
Use `--manifest PATH` for another version-1 corpus manifest.
`--root` must identify this reader's SDK checkout.

## Expected result

Exit code `0` means the SDK decoded the file and its JSON survived typed reconstruction and reference validation.
The command prints the output path, fingerprint, document hash and evidence counts.
It always reports `portable_complete: false`.
Its `document.json` also carries `kit.research_read_status = unqualified` in document metadata. The public reader can open that file for inspection. Public writing and conversion reject it before staging a destination, even when the side receipt is absent. Regenerate older research artifacts to attach the marker.
Complete semantic qualification and native acceptance remain unavailable. Bounded source-owned meanings can be independently measured without qualifying the complete feature or document.

The reader preserves established midplane extrusion intent as `mid_plane` with
`symmetric: true`. This bounded mapping does not resolve other native records.
See [midplane termination](../../Changes/Solidworks/Inspection/Parts/SolidworksMidplaneTermination.md)
for the source-bound verification and limits.

| File            | Content                                                                                          |
| --------------- | ------------------------------------------------------------------------------------------------ |
| `document.json` | Unchanged SDK `CadDocument` serialization, including retained native evidence                    |
| `receipt.json`  | Exact source identity, decoder inputs, output hash, field paths, records and unresolved findings |

Output directories use mode `0700`, and files use `0600` where the operating system supports these permissions.
The receipt is published last.
Treat a directory without its receipt as incomplete after an interrupted process.
Preserve incomplete artifacts for diagnosis and select a new output path for the next attempt.
The command refuses an existing directory or symlink.

## Evidence contract

The receipt records the corpus revision, manifest hash, path, Git blob, source hash, size and prefix.
The selected path must resolve to that blob in the pinned Git tree.
The command reads committed bytes rather than the working copy.
It checks actual size, SHA-256 and prefix before decoding.
SLDASM, other formats and embedded Kit documents are rejected.
This command checks the selected asset, not the entire manifest or independent authorship.

The receipt also records the SDK revision, a digest of Python source hashes, research tool hashes, Python version and options.
Source changes detected during decoding reject the attempt.
Inputs are limited to 256 MiB, neutral JSON to 64 MiB and receipts to 32 MiB.
The evidence walk has a 200,000-entry bound.

Field paths are JSON pointers into the serialized document, including `$tuple` and enum wrappers.
Records are `typed_unverified`, `partially_interpreted` or `native_only`.
Inherited provenance identifies an enclosing record, not a proven byte location for each field.
Absent provenance remains unavailable.
Numeric confidence does not qualify a field.

SOLIDWORKS part equations retain their source text and link quoted references to known global variables or exact, unique `dimension@feature` names. The receipt reports missing or ambiguous right-hand references as `unresolved_equation_reference`.

The public write and conversion APIs reject parts that carry these unresolved equation references, including when exporting to interchange JSON. The research reader's evidence files remain available for inspecting those parts.

Unresolved entries include native-only definitions, retained bytes, `native:` codes and reader diagnostics.
Complete extrusion and revolution direction, frame and operation domains remain explicitly unqualified. The bounded campaign projections below retain their exact measured limits.
Every receipt retains the missing independent source-inventory and acceptance requirement.
Fields omitted by the existing reader cannot be discovered solely from its output.
Consequently, the receipt reports byte accounting as unavailable and never claims a complete unresolved-byte census.

Retained native bytes are research evidence and can contain the source design.
They are not portable design semantics or an authorized writer template.
See [the replay-evidence gotcha](../../Gotchas/Research/Readers/Qualification/ReaderReplayIsNotPortableSemantics.md).

## If the command fails

Exit code `1` reports a bounded JSON error on standard error.
Missing Git objects require the pinned commit to be fetched.
Digest, prefix or blob mismatches require the intended manifest and source revision to be restored or reviewed.
Unsupported records and model-validation failures require decoder research rather than relaxed checks.
An existing destination requires a different output path.
No successful receipt is written for a rejected attempt.

## Verification boundaries

### Bounded campaign intent

The [campaign semantic register](../../../re/CadCampaign20261204/SemanticDelivery/Register.json) records independently measured reader repairs across the 268 original admitted archives: 120 midplane/offset, 30 two-direction, 66 cuts, 40 thin and 12 standalone rectangle controls. These counts describe control files, not completed feature families. Exact accepted revisions, source hashes and independent root checks remain separate from native capture revisions.

The [thin intent reader](../../Changes/Solidworks/Inspection/Parts/SolidworksBoundThinIntent.md) exposes a dedicated `ThinExtrude` definition with source-owned live depth, both wall controls, selected open line, wall mode and independent axial reversal. It preserves actual saved constraints and binds the output body only after complete source ownership and geometry corroboration. Both public geometry modes retain the intent; an opted-out body measurement is not requested. D6 activity, ancillary meanings, unsupported constructions, heldouts and native converted-output acceptance remain open. The 40 private control files remain outside the repository; sanitized decoded intent and 920 native comparisons are retained with the accepted source.

The [offset-plane source grammar](../../Changes/Solidworks/Inspection/Parts/SolidworksOffsetPlaneSourceGraph.md) retains the measured schema1 MO19000 parent-wrapper and offset-control nodes through their actual linked source map. It admits only the saved-source branch and explicitly refuses unsupported component targets and optional wrappers. The three positive-offset pilot files retain source-owned values of 15, 18 and 15 mm; this grammar stage does not change the public static plane definition or support-plane parameter link. Raw construction flags, negative and alternate-parent domains, a dedicated live model and native output acceptance remain separate work. The original CAD and complete SDK JSON stay on the PC; only filtered source and comparison receipts are published.

The [standalone rectangle repair](../../../re/CadCampaign20261204/SolidWorksRectangleSemantics/AcceptedSource.json) preserves the actual zero-body sketch history. Cut and two-direction repairs retain their source-owned controls and physical frame/direction proofs rather than inferring meaning from a body or parameter name. Unsupported source graphs remain native and unqualified. Writers retain their feature and source-evidence refusals.

### Discovery census

On a completed **Workflow quality** run, download the `SolidworksDiscoveryCensus-<attempt>` artifact. It contains `SolidworksDiscoveryCensus.json` for all 25 native parts in the P01, P03 and P04 discovery families. The census uses the tested revision's Git objects and verifies each capture against the original exact receipt hash. Its alternate reader manifest binds the path, blob, byte count, SHA-256 and prefix. The historical 58-part reader check continues to use the pinned corpus manifest.

The `boundary` field records whether the low-level native model and the process-based research reader each decoded a part. A native decode followed by a reader rejection localizes the failure to the later reader boundary. On successful reads, the report gives separate native and neutral comparisons to the measured file, including dimensions, equation text and bindings, operation codes, world-space sketch segments and observed support. Inspect the underlying records when a diagnostic comparison differs. Names and counts in the report serve this fixture census and do not establish semantic identity across formats.

The census uses mass and centroid values from the saved independent measurements. For the two Front Plane P03 direction cases, it derives expected Z bounds from the measured centroid and blind-boss depth. It checks both P04 cut-centering equation bindings against each saved part's measured source. Other semantic mismatches and decoder rejections appear as research findings unless they affect a required check. Unverifiable inputs and invalid reader receipts fail the census. Use [the change entry](../../Changes/Research/SolidWorksDiscoveryCensus.md) for scope and evidence.

The hosted support check also requires all eleven P04 cuts to retain their native face support and expose the expected `BlindBoss` producer in the neutral sketch selection. The [face producer comparison](../../Changes/Research/Readers/SolidWorks/SolidWorksCensusFaceProducer.md) describes the check and the separate licensed readback.

The [timeline comparison](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryTimeline.md) compares the active configuration and the ordered roster of authored sketches and extrusions with the licensed reopen measurements.

The [extrusion direction comparison](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryOperationAxes.md) compares each one-sided P03 and P04 extrusion's signed world direction with the licensed sketch pose and reversal flag. It also follows the neutral sketch identifier to the profile specified by the capture recipe.

The [profile section comparison](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryProfileSections.md) compares the saved closed loop's area and world-space centroid with the licensed section measurements.

The [body measurements comparison](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryBodyMeasurements.md) compares the typed single-solid volume and centroid with the licensed body measurements.

The [parameter role comparison](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryParameterRoles.md) verifies the measured roster of names and each observed driving, derived or reference role.

The P04 termination check uses the same measured receipts. It requires ten matching blind cut depths and one typed cut with the through-all end condition and an absent length. The source evidence retains native code 1. Destinations require separately qualified reconstruction. [Depthless through-all cut projection](../../Changes/Research/Readers/SolidWorksThroughAllProjection.md)

The inch-length check verifies seven named, feature-owned resolved dimensions and three blind depths in the inch variants. Display metadata identifies the source unit and its native property stream. P04's six sketch dimensions remain outside this check while their configuration-stream ownership is unresolved. [Resolved-feature inch lengths](../../Changes/Research/SolidWorksResolvedInchLengths.md)

The native reader [indexes inch scalar names per owner](../../Changes/Research/Readers/IndexedInchScalarBinding.md) across direct and linked-child binding.
Duplicate-name candidates retain the existing unresolved status.

The census also retains [principal support-layout candidates](../../Changes/Research/PrincipalSupportEvidence.md) with hashed native spans and explicit unresolved ownership.
Its support-evidence gate checks 25 measured plane identifiers, including three YZ variants.
These candidates do not change production support decoding or establish semantic qualification.

[Direct adapter writes](../../Changes/Research/DirectAdapterWriteSafeguards.md) apply the registry's research, inch-length and equation safeguards before output mutation.
The [support write gate](../../Changes/Research/SolidWorksSupportWriteGate.md) also rejects native-derived sketches with fallback, missing or unframed support evidence.
Native reading and manual serialization remain available for inspection.

### Historical corpus

Remote process coverage exercises actual pinned files, typed reconstruction, tamper rejection and overwrite refusal.
The corpus scenario requires every one of the 58 pinned parts to decode and reconstruct successfully.
Any individual rejection fails that gate rather than passing through an aggregate success threshold.
Four concurrent CLI processes bound execution overhead without changing the expected outcomes.
This requirement covers the existing research projection, not independent semantic qualification.
These checks run in the existing workflow-quality job.
No local tests or CAD experiments ran for this implementation.
Use the step register and PR comments for exact-revision results.
Rendered usability and full language conformance remain unverified.

## Related information

- [Reader source](../../../re/automation/SolidworksReader.py)
- [Evidence census](../../../re/automation/ReaderEvidence.py)
- [Neutral contract audit](NeutralContractAudit.md)
- [Pinned corpus](PinnedCorpus.md)
- [Parallel sessions](ParallelSessions.md)

Unresolved equation and inch-dimension markers block public and direct interchange writes even after the source format is relabeled. See [retained semantic markers](../../Changes/Research/Qualification/ReidentifiedWriteMarkers.md).

The bounded positive offset-plane refinement uses a dedicated live definition and the actual source-owned distance rather than a parameter-name heuristic. It reconciles the complete inverse transform in source metres before converting the world frame to millimetres. See [live offset-plane source intent](../../Changes/Solidworks/Inspection/Parts/SolidworksBoundOffsetPlane.md) for the measured domain, native-principal producer limitation and pending qualification. Unsupported source branches retain native custody; writers refuse the dedicated definition.

### Absent chamfer termination metadata

The reader omits an inapplicable `end_condition` attribute when a chamfer has no termination code.
It retains raw null termination metadata, required termination gaps in other families and every actual unsupported code.
The [bounded repair](../../Changes/Conversion/Solidworks/Readers/Metadata/AbsentTerminationMetadata.md) records real SDK/archive controls.
This removes a manufactured diagnostic and establishes no new chamfer semantics, native writing or conversion acceptance.

The [simple-hole diagnostic](../../Changes/Research/Readers/Holes/SimpleHoleDecoderCensus.md) records unchanged twenty-archive evidence. Duplicate D1 inch dimensions, through-all fields and high-precision metric circle binding remain unresolved; the diagnostic changes no production rule.

## Rounded metric move dimensions

The reader preserves an exact move coordinate when its unique owned native scalar agrees with the saved metric display precision.
For example, the archived 13.125 mm coordinate retains its exact value while its displayed `13.13` text remains separate evidence.
Ambiguous owners or scalars and unknown or inconsistent formatting remain unresolved.
See [the bounded scalar-binding evidence](../../Changes/Research/Readers/Dimensions/MoveMetricScalarBinding.md).
This mapping does not resolve other native records or establish complete portable semantics.
