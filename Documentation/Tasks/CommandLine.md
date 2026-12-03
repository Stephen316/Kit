# Use the Kit command line

## Purpose

Convert CAD files without writing Python.
Inspect decoded records when developing an adapter or researching a format.

## Before you start

Install `uv` and Python 3.11 or later.
Use a Kit revision that contains the command-line interface.
A release published before this change does not contain the `kit` executable.
Preserve the original CAD file and select an unused destination.

From a source checkout, install the command as an isolated tool:

```sh
uv tool install .
```

For Fusion container stream extraction or native inspection, install with `uv tool install --python 3.14 .`.
These views require Python 3.14; container inventory remains available on older supported interpreters.

For a published release containing this interface, use `uv tool install unicad-kit`.
For repository development, follow [repository installation](Install.md), then use `uv run --frozen kit`.
The full CLI module command is `uv run --frozen python -m KitCli`.
`uv run --frozen python -m convert` supports SDK formats, decoding, and conversion.
Research execution uses `kit research` or `python -m KitCli research` so process access stays outside the SDK runtime.
All commands below assume the installed tool is on `PATH`.

## Find a format

List installed readers and writers before selecting a conversion:

```sh
kit formats
kit formats --json
```

Select one primary identifier or alias to inspect its registry entry:

```sh
kit formats solidworks.sldasm
kit formats solidworks.sldasm --json
```

The alias selects the SOLIDWORKS entry, whose primary identifier is `solidworks.sldprt`.
Check `write_extensions` and `write_aliases` when they differ from the reader fields.
The assembly alias does not enable assembly writing.
Text output includes aliases and a reminder that registration does not qualify a conversion.
JSON output retains its list shape, containing one entry for a matching selection.
An unknown identifier exits with status `1` and directs you to `kit formats`.
Matching uses the registry's case-insensitive identifier and alias rules, rather than filename suffixes.

Expected result: registered input and output identifiers, with their separate suffix and alias limits.
Use [format selection](SelectFormat.md) and the adapter references to check feature and version limits.
Discovery does not verify native opening, editing or rebuilding.

## Convert a file

Supply a real source named `model.f3d` with features supported by the SDK before running this example.
The destination `model.json` must be unused.

```sh
kit formats
kit convert model.f3d model.json
```

The source reader is selected from the content and filename.
The destination suffix selects the writer.
Unknown or ambiguous suffixes require `--to FORMAT`; the CLI does not fall back to another output type.
An explicit format still retains the selected writer's filename constraints; JSON output requires a `.json` pathname.
For explicit format selection, use the registered identifiers or aliases:

```sh
kit convert model.f3d model.json --from fusion.f3d --to interchange.json --json
```

`kit formats --json` lists format identifiers, aliases, suffixes, and independent read/write availability.
The SOLIDWORKS entry includes bounded `.SLDPRT` writing. `.SLDASM` remains read-only.
For eligible part output, supply the matching offline measurement with `--native-measurement RECEIPT`.
Fusion CLI writes require an [exact Fusion receipt](../Changes/Fusion/Adapter/NativeEvidence/FusionMeasuredPublication.md).
The current receipt covers a constrained cuboid and must match the full output archive.
See the [measured part publication requirements](../Changes/Solidworks/Construction/SolidworksMeasuredPartPublication.md).
The [measured cold-read part route](../Changes/Commands/Parts/SolidworksColdReadParity.md) also accepts eligible `.SLDPRT` sources through complete independent regeneration, source-document equality and exact output receipt matching. Its source-native records remain subject to that writer qualification; other routes retain the generic portable guards below.
Format registration does not establish complete feature coverage.

Expected result: the output file and a conversion report, or a nonzero exit with an error.
The report includes usability claims, transfers, dropped capabilities, external requirements, and writer diagnostics.
The command always uses strict reading and `allow_carrier=False`.
It also requires every capability transfer to be native; mixed transfers and intrinsic target-limitation carriers are refused before output publication.
It refuses native-only feature definitions or sketch geometry before writing, including in nested components.
Component, mate, mate-entity, sketch-entity and sketch-constraint kinds must be known nonnative values.
Native enum values, `"native"` strings and unknown kind strings are refused even when their links or geometry objects are valid.
Retained native payloads, opaque B-rep records, and explicit incomplete assembly references or transforms are also refused.
Nonempty FreeCAD `external_documents` metadata is refused because its sidecars bypass parent qualification; see [metadata sidecars](../Changes/Commands/ExternalDocumentGuard.md).
Nonempty FreeCAD `objects` metadata is also refused because text-only properties can replay a captured graph; see [captured objects](../Changes/Commands/CapturedObjectGuard.md).
Assemblies with placed instances remain inspection-only because their placement history has no qualified SDK contract; see [assembly placement](../Changes/Commands/AssemblyPlacementGuard.md).
Retained source keys and binary metadata values are refused through nested containers and embedded documents; ordinary provenance text and digests remain eligible.
Local B-rep, meshes, or bodies without a feature timeline are refused, including nested documents and local assembly geometry.
Every document requires model feature history; parameter-only and empty assembly documents remain inspection-only.
An entirely inactive timeline cannot supply that history, and standalone support planes require SDK geometry qualification; see [active history](../Changes/Commands/ActiveModelHistory.md).
Each sketch requires a reference feature, including nested sketches; see [sketch history](../Changes/Commands/SketchHistoryGuard.md).
Every sketch requires active driving dimensions, including solid profiles, and a matching SDK regeneration contract; see [model qualification](../Changes/Commands/ParametricModelGuard.md).
Definitionless operations and native, imported, or unknown feature kinds are refused; a supported sketch reference cannot substitute for a typed generator of local geometry.
Each B-rep body must link to a local design body with a typed generating final feature.
Final generators and their transitive feature dependencies must remain active; suppression in any configuration is refused conservatively for those body histories.
Creation requires validated controls and an active declared profile reference; modifiers require generated inputs, and boolean combine requires two distinct generated operands.
Creator contours currently support one finite positive-radius circle or a simple closed three/four-sided straight ring; member tags must match geometry, and more complex profiles remain inspection-only.
Body and B-rep conversion also requires Python 3.14 and a matching SDK Fusion authoring/native-state regeneration contract; generic typed histories remain inspection-only.
Strict `kit decode` also reads the bounded independently drafted two-sided circular XY family.
The source-qualified principal XZ frame is also supported after independent live and mixed-space snapshot checks.
Both taper controls, parameter owners and analytic solids remain available in its neutral inspection document.
`kit convert` still refuses this read-only family before replacing a destination.
[Source boundary and verification](../Changes/Fusion/Readers/FusionIndependentDraftReader.md)
Meshes are refused because their model has no typed ownership link to a generator; provenance and free-form ownership tags do not establish one.
Use `kit decode` or the pinned research readers to inspect those unsupported semantics.
It does not expose an option to bypass the output policy.
An unsuccessful policy check preserves an existing destination through the SDK staging boundary.
Fusion encoding refuses unsupported source attributes and source version extensions. [Fusion source extension guard](../Changes/Fusion/Adapter/Preparation/FusionSourceExtensionGuard.md)

A successful command reports writer evidence.
It does not independently verify target-application opening, editing, or rebuilding.
Use [result evaluation](InspectResult.md) for acceptance requirements.

CAUTION: `--overwrite` permits replacement of existing output files, including companion files managed by an adapter.
A bundle write refuses when an output file conflicts with a directory or an output directory conflicts with a file.
Choose a destination in a different directory to avoid a companion name conflict.

```sh
kit convert model.f3d model.json --overwrite
```

Use `--configuration NAME` to select a named configuration.
Run `kit convert --help` for the complete option list.

## Decode and round-trip a basic Fusion cuboid

The basic part workflow covers the authored axis-aligned XY cuboid with one fully constrained rectangular sketch and one untapered solid extrusion. Its three driving dimensions are width, depth and height. Start with a native `.f3d` admitted by the same strict authoring contract, or author the neutral Kit JSON using the SDK.

```python
from pathlib import Path

from convert.adapters.Fusion import MakeFusionDoc
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec

model = MakeFusionDoc(DocumentSpec(
    "MVP driven box", "height", 20.0,
    ProfileKind="cuboid", WidthMm=40.0, DepthMm=30.0,
    ConstrainRectangle=True, SketchName="Box profile",
    ExtrusionName="Box extrusion", BodyName="MVP box",
))
Path("Model.json").write_text(model.to_json(), encoding="utf-8")
```

```sh
kit convert Model.json DrivenBox.f3d --json
kit decode DrivenBox.f3d --layer native -o NativeRecords.json
kit decode DrivenBox.f3d -o Inspection.json
kit convert DrivenBox.f3d Readback.json --json
kit convert Readback.json RoundTrip.f3d --json
```

The native decode exposes typed records. The neutral inspection exposes the sketch, two history steps, one body and seven parameters. Both `kit decode` outputs are inspection reports. Pass the JSON produced by `kit convert` to the writer because it carries the SDK regeneration contract. The 40 × 30 × 20 mm example round-tripped byte-for-byte in fresh CLI processes. CLI write success supplies writer evidence. Native open, edit, rebuild, save and fresh reopen are separate checks on the exact output archive.

The exact 40 × 30 × 20 mm output with SHA-256 `847fd597982cd101a617cd512168d00c4357acc6d6a12d36a4bc5cc8baf8140d` also passed a controlled Fusion 2706.1.17 smoke test. Fusion opened and rebuilt the part, changed `height` from 20 to 25 mm, and rebuilt the solid from 24 to 30 cm³. Fresh reopens verified the edited and restored saves in separate processes, and independent controls passed before and after. The native summary SHA-256 is `9507be60ff6b72534c1ce62304a0a0a31820215446584a88405eda739656a2f9`.

Kit strictly reads both Fusion-resaved models at the expected heights. Ordinary `kit convert` refuses both saved variants with `UnqualifiedGeometry`. Use `kit decode` to inspect those saves and retain the original inputs. Arbitrary vendor saves, assemblies, drawings and cross-format conversion are outside this basic workflow. [Constrained sketch and cuboid format](../Changes/Fusion/FusionConstrainedRectangles.md)

### Re-encode an unchanged fixed-rectangle Fusion save

For the admitted fixed XY cuboid, the SDK can rebuild the `.f3d` from its source-native records. Inspect first with `kit decode Edited.f3d --layer native -o NativeRecords.json`, then use the installed Python SDK:

```sh
python -c "from pathlib import Path; from convert.adapters.Fusion import ReencodeCuboid; print(ReencodeCuboid(Path('Edited.f3d'), Path('Reencoded.f3d')))"
```

Use a new `.f3d` destination. The input is the original saved archive. The SDK keeps the native model unchanged and checks its complete typed readback before publication. Change dimensions in Fusion if needed. The SDK does not accept edited native records or edited model JSON in this route. [Supported source profile and exact native verification](../Changes/Fusion/Adapter/NativeEvidence/FusionSavedCuboidReencoding.md)

## Prepare a Fusion circular span candidate

Use a model-authored Kit interchange JSON document containing one identity-XY circular sketch and an untapered solid extrusion. The supported extents are unequal two-sided distances, symmetric total length, and symmetric per-side distance. Supply explicit owned distance and taper parameters and the body's material and appearance through the neutral model. Symmetric extents use one distance and one shared zero taper. [Symmetric span preparation](../Changes/Fusion/Adapter/Preparation/FusionSymmetricSpanPreparation.md)

```sh
kit prepare-fusion model.json measurements/candidate.f3d
```

Create the destination directory first. The command claims a new destination and prints the candidate's SHA-256 digest and byte count as JSON. It reports `status: "prepared"`, `vendor_loadable: false`, and `application_usable: false` because Fusion acceptance still requires separate measurement. Retain the exact archive for those measurements. Running preparation again can generate a different archive.

For native material comparisons, see [Fusion color control precision](../Gotchas/Conversion/Fusion/Materials/FusionByteColorControlPrecision.md).

Add `--finish-mode direct-modern-v1` to prepare a separate document-owned body finish. The default uses a shared intrinsic appearance. The SDK entry point is `convert.adapters.Fusion.PrepareNeutral(document)`. [Separate Fusion body appearance](../Changes/Fusion/Adapter/Preparation/FusionDirectModernSpanPreparation.md) See [Fusion circular span preparation](../Changes/Fusion/Adapter/Preparation/FusionNeutralSpanPreparation.md) for the input restrictions. `kit convert` continues to use its existing writer policy.

## Publish an exactly measured Fusion circular span

```sh
kit publish-fusion model.json candidate.f3d receipt.json measured.f3d --evidence native-evidence
```

Pass the original model and the exact archive retained from `prepare-fusion`. Use a new destination in an existing directory. The command verifies the two independent native edit and restore cycles, both controls, and the original archive digest. The separate-finish v2 contract admits the exact Blue discovery and Green holdout receipts. Each additional archive requires an independently qualified receipt. [Fusion measured span publication](../Changes/Fusion/Adapter/Publication/FusionSpanMeasuredPublication.md) [Separate-finish receipt requirements](../Changes/Fusion/Adapter/NativeEvidence/FusionDirectMeasuredPublication.md)

## Decode a file for development

Supply a real source named `part.SLDPRT` before these examples.
The neutral view works with registered readers and emits a development report.
Its `document` field contains the SDK document JSON.
The [bounded circular rim-fillet reader](../Changes/Fusion/Readers/FusionCircularRimReader.md) exposes the same strict source inspection through SDK and ordinary CLI, retaining read-only conversion refusal.
The report records `kind: "kit.decode"`, `layer`, and the explicit `partial` selection.
It is not an interchange document accepted by `kit convert`.

```sh
kit decode part.SLDPRT -o decoded.json
```

For qualified XY circular NewBody extrusions, the strict reader also accepts untapered two-sided distance extents with signed offset starts.
The report preserves first/second distance, start-offset and taper parameter roles and measured solid geometry.
These documents remain inspection-only; `partial: false` does not authorize native writing or conversion.
See the [offset-start reader scope](../Changes/Fusion/Readers/FusionOffsetStartReader.md) for admission limits and evidence.

Without `-o`, the command prints JSON to standard output.
A saved decode file is written atomically and protected from replacement by default.
New files respect the process umask; replacement preserves existing permission bits.
Home-relative source and destination paths are expanded before alias validation.
The command rejects the source itself, symlink aliases, and existing hardlink aliases as destinations.

Use the container view to inspect SOLIDWORKS or Fusion archive records:

```sh
kit decode part.SLDPRT --layer container
kit decode part.SLDPRT --layer container --stream Header2 -o header.json
```

The inventory includes names, offsets, sizes, and CRC values.
Fusion records also include the ZIP compression method and directory flag.
`--stream` adds the exact named payload as base64 within the JSON report.
It accepts at most 16 MiB of decoded stream data.
SOLIDWORKS container inspection limits total decoded streams to 128 MiB before each inflation.
Other read paths retain their existing SDK resource limits.
The command does not extract archive-controlled filenames onto the filesystem.

For a real `design.f3d` file, inspect the typed native model:

```sh
kit decode design.f3d --layer native -o native.json
```

This view calls the production Fusion document codec and static state encoder.
It includes the supported typed entity, reference, geometry, history, and material records.
Unknown or unsupported native layouts fail explicitly.
Native structural decoding has a different coverage boundary from neutral conversion and editable output.
The native-state report is a development artifact, not an interchange document for `kit convert`.

Use `--partial` only with the neutral view for research:

```sh
kit decode design.f3d --partial -o partial.json
```

This option selects `strict=False` in the reader.
Inspect the returned diagnostics and opaque payloads before interpreting the result.
A partial decode does not establish conversion support or target editability.
`--configuration` is available only for the neutral view.
`--stream` is available only for the container view.

## Deterministic research

Use [the research CLI](ResearchCommandLine.md) for PR #94 pinned readers and existing controller/supervisor commands.
Working-file inspection reports remain distinct from committed-input documents, receipts, and run summaries.

## Limits and recovery

| Condition                                                       | Behavior and action                                                     |
| --------------------------------------------------------------- | ----------------------------------------------------------------------- |
| CLI input exceeds 256 MiB                                       | Use the Python SDK with an appropriate resource policy                  |
| Argument exceeds 4096 characters or contains control characters | Supply a shorter printable argument                                     |
| Source is missing or not a regular file                         | Supply an existing file                                                 |
| Destination already exists                                      | Select another path, or preserve a copy before using `--overwrite`      |
| Format or feature is unsupported                                | Read the format reference and retain the source for implementation work |
| Container inspection succeeds                                   | Do not infer member decoding, feature coverage, or native acceptance    |
| Fusion stream extraction or native inspection requires 3.14     | Install with `uv tool install --python 3.14 .`                          |

The CLI adds no CAD application, debugger, or research runtime dependency.
It exposes existing codecs and does not implement unresolved format semantics.
Only Fusion and SOLIDWORKS currently have container views.
Only Fusion currently has the typed native view.
Source suffixes select those developer views; use `--from` when a filename has another suffix.

Exit status `0` indicates command completion, `1` indicates an operational failure, and `2` indicates invalid usage.
An interrupted command returns `130`.
Operational errors are JSON records on standard error.
Argument errors use the parser's usage message.
`--json` conversion reports contain no progress text on standard output.
Run `kit --help` or `kit --version` for discovery.
`--version` is a top-level option; place it before a subcommand.

Tests execute only in remote CI.
See the [change record](../Changes/Commands/CommandLineInterface.md) for verification evidence and limits.

## Related information

- [Python API](../GettingStarted.md)
- [Format selection](SelectFormat.md)
- [Research tools](../Reference/Research/Tooling.md)
- [Fusion archive inspection](../Gotchas/Conversion/Fusion/FusionArchiveInspection.md)
- [Entry-point specification](https://packaging.python.org/en/latest/specifications/entry-points/)
- [Argument parsing](https://docs.python.org/3.11/library/argparse.html)
