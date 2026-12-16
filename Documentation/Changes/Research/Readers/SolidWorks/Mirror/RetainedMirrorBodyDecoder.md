# Retained mirror-body decoder

## Behavior

The research callable `InferenceGrid.Authoring.Mirror.Decode.Decode(source_bytes)` reads the source archive without a CAD runtime.
It returns the selected solid, its owning extrusion, the output atom, the referenced datum, and the reflection transform.
It follows typed references and the output-to-source atom map.
Names are returned from their owning name records.
Names do not select the operation or establish ownership.

The reader consumes the complete linked configuration and resolved graph.
Its grammar extensions are local to the research call.
They do not change the pinned SDK or production registries.

## Use

Use the SDK checkout and reader revision recorded in `FieldCycle.json`.
The source must be a retained ordinary version-19000 part with schema-1 mirror records.
Run from the research checkout with its configured Python environment:

```powershell
python -B re/automation/InferenceGrid/Authoring/Mirror/ReadSource.py PATH/FieldCycle.json PATH/Source.SLDPRT
```

The command returns JSON with source identity, typed ownership spans, mirror options, plane data, and the reflection matrix.
The callable accepts source bytes only.
Native receipts are comparison inputs to the separate verifier.

To repeat the retained comparison, select an unused output path:

```powershell
python -B re/automation/InferenceGrid/Authoring/Mirror/VerifyRetained.py --snapshot PATH/Status.json --config PATH/FieldCycle.json --output PATH/NewMirrorReport.json --match re/automation/Acceptance/RetainedMirrorBody/Retained.json
```

Expected result: 18 cases and 72 archives match their independent retained observations.
A changed receipt roster, failed identity check, or unsupported grammar stops verification.
Preserve the refusal and investigate its owning field.

## Verification

[Retained evidence](../../../../../../re/automation/Acceptance/RetainedMirrorBody/Retained.json) binds the SDK revision, decoder hashes, capture results, checkpoints, and source digests.
All 72 archives matched body selection, seed ownership, datum ownership, merge/knit state, and reflection.
The first case supplied discovery inputs; 17 other cases remained held out during grammar development.
The archive set includes baseline pairs, driving seed-width edits, and inch display-unit saves.

Five source mutations were refused: merge, knit, substituted datum, unknown schema, and truncation.
A source with renamed owners decoded correctly.
The verification process denied process launches, socket connections, dynamic library loads, and vendor automation imports during source decoding.
No live vendor calls occurred.

The initial reviewer-process CI run detected stale planning views after the register update.
The unchanged planning generator rebuilt four affected views, and its consistency check passed.
The repair preserves the fixture assertions and all CI gates.

[Loader findings](../../../../../../re/solidworks/records/RetainedMirrorBodyDecoder.md) explain the recovered fields and rejected hypotheses.
[The integer-array gotcha](../../../../../Gotchas/Research/Readers/SolidWorks/Mirror/IntegerArrayGrowthWord.md) records the separate count and growth words.

## Limits

The measured scope is the retained, single-plane, unmerged body-mirror recipe on SOLIDWORKS build 34.4.1.
Other schemas, feature mirrors, merge/knit modes, external datum transforms, and additional mirror planes remain unqualified.
The decoder does not write CAD output or qualify a conversion route.
`native_acceptance` remains `not_established`.
The CAD success criteria and broader mirror-family tasks remain open.
