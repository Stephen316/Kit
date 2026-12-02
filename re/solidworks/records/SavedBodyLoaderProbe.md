# Saved-body loader and scene source anchors

The six saved rectangular Boss controls used SOLIDWORKS 34.4.1.1011.
The installed executable SHA-256 `200ac2597814daaead89c1de698a45341850fa2fe0d8c094debb316009e7ea7f`
matches the native receipts. The [source ledger](SavedBodyLoaderProbe.json)
pins the original model and kernel DLLs for that exact build. The prior
[#121 ordinary body-to-atom record](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/PartBodyAtomBinding2026.md)
studied build 34.5.2.0604. The addresses below belong to 34.4.1.1011.

## Static producer and reader boundaries

| Selected boundary | Exact build source behavior |
| --- | --- |
| Model association producer, `moAtom_c::setBody` at `0x4bcfa490` | Requires an actual body and producer feature. Passes atom word `+0x140` to `setAtomId` at `0x4bcfa4c9` and the producer's virtual `+0x188` result to `setLastModifyingFeatureID` at `0x4bcfa4e0`. Retains the resulting body at atom `+0x160` and producer at `+0x148`. Its conditional body timestamp update is a separate branch. |
| Ordinary active partition path, `moPart_c::loadExternalBodies` at `0x4c23bc80` | Selects the configuration's storage path and can enumerate an attached partition. Builds an atom-to-feature index from the actual feature output atom objects. The selected ordinary branch reads the body atom ID at `0x4c23c8bd`; a positive ID or exactly one returned body can reach `replaceBody` at `0x4c23c95d`. The no-ID arm passes a null index. |
| Indexed replacement, `moPart_c::replaceBody` at `0x4c1ccc30` | Reads the body atom ID at `0x4c1cccd4`. When the indexed output arm runs, it resolves the positive body atom through the part's atom manager at `0x4c1cd09f`, obtains this feature's output objects at `0x4c1cd0c7`, and requires the resulting object to be present in that output array. A selected eligible branch can install the result at `0x4c1cd21f`. Feature predicates and subsequent cleanup still apply. |
| Rollback mark resolution, `s_resolvePMarkAndBodies` at `0x4c334ed0` | Enumerates the selected partition marks and maps actual `getId()` results to mark objects. `moPMarkRecord_c` serializer `0x4bb19b30` reads a signed integer to `+0x18`. Save uses the live mark at `+0x10` when present and the saved integer otherwise. The feature getter at `0x4b706910` reads this record through feature `+0x3d0`. |

The atom ID and last modifying feature ID are written by one association
operation. The model path above supplies no full profile-geometry comparison
at the output membership check. The six [saved-body controls](SavedBodyOwnershipEvidence.md)
still lack kernel `BODY_MATCH`. The different edited partition substitution
shares the two identifiers, the archive atom stamp words, and both recorded
marks. It has a different shell. These observations leave an independent
warm-cache lineage rule unresolved. The source probe does not establish a
save-time kernel transmission branch or claim that a particular loader arm ran.

## Sketch-block inherited scene state

The actual `moSketchBlockMgr_c` serializer invokes the feature serializer
before its own GUID and settings records. The lightweight concept serializer
calls the lightweight node serializer first. For the matching modern
non-database path, the node serializer reads its name object, then its signed
flags field `+0x0c`, flags field `+0x28` and link word `+0x08` in order.
The node version gates also cover the later tail word and text. The separate
lightweight child-list presence word belongs to the concept serializer.

With the previously verified compact reader span, this assigns the first
scene word at Config-0 offset 22803 to the inherited node flags. It leaves
the meaning of bit 0 unclassified and preserves the independently serialized
link value. A change to this word should not relax body association.

The resolved trim surface's `moSimpleSurfIdRep_c` slot `+0x28` selects
`0x4bba9930`. Its serializer calls the base routine `0x4bba7a20` before
reading or writing a signed integer at object `+0x38`. This is a source
boundary for the typed contour probe. Full generic linked grammar and
selection of any reached virtual reads still require separate evidence.

## Native observations still needed

The sole native owner can use the three pinned originals below before
considering any private substitution. All come from `SavedReadAudit.json`
SHA-256 `c1ed46dabbcd3705c4a8f17e6bf8a8aa233dbcbaca5a4bc90367e538b56f4465`.

| Input | Archive SHA-256 | Contrast |
| --- | --- | --- |
| Probe1Edited | `5af54aff1d9d677432f86f8eb3651c5f1a90c0e6ddf19ff5de47e81e94979b62` | Expected 8200 mm³ and marks 8 and 2 |
| Probe2Edited | `fa5c3885cb820a804f62f104ce1a4bcb6dd4758f7caa6536686a650e2613e61c` | Expected 9200 mm³ and the same marks |
| Probe1Restored | `00ce782a8eeb27234084dd9ab59d901870155904afc36f80d05ba4760d9363e0` | Expected 8000 mm³ and marks 10 and 2 |

Record initial-open status and body measurement before explicit rebuild,
with a fresh process for each sample. Rebase against the loaded `sldmodu.dll`
with the ledger digest. Capture ordinary call-site occurrence and the already
returned body atom ID at RVA `0x10fc8c3`, put the actual selected body and
owner-map inputs at `0x10fc95d` in one event, and correlate the actual atom
manager return at `0x108d0a4` with feature output membership and the installed
body/feature at `0x108d21f`. If a mark stop is needed, `0x11f56fa` and
`0x11f5749` cover enumeration and first ID lookup. If the selected arm never
occurs, preserve the missing event with the actual observed path. Leave
timestamps and atom stamps in separate columns. Reuse an existing getter
return because another invocation may update the pointer mirror.

For a separate private same-mark contrast, keep the exact Probe1Edited host
and transfer only Probe2Edited's selected active partition. The original
[offline contrast](SavedBodyOwnershipEvidence.md) establishes its different
shell and the common numeric IDs. Native startup and post-rebuild outcomes
for this substitution remain unmeasured.

## Reproduce the static source ledger

Use the pinned `VerifyRuntimeOwnerSources.py` from #121 revision
`9e622542ab662366a47eb45f7b4761c2e5682694` and the exact installed originals
in a local research environment. The builder checks the verifier digest.

```text
python re/solidworks/records/BuildSavedBodyLoaderProbe.py --bin-directory <vendor-install> --source-verifier <pinned-121-verifier> --output <unused-ledger>
python <pinned-121-verifier> --bin-directory <vendor-install> --record <unused-ledger> --output <unused-replay-receipt>
```

Independent passes reproduced ledger SHA-256
`868c4343357d72ac4f2efb40449a0c3969981974db0075c99858e5c329434829`.
The source verifier passed two image hashes, 13 function spans, 16 selected
call windows, nine RTTI/locator windows, five imports and three virtual slots.
REA 6.7.0 recognized the originals but its fresh Ghidra import reached the
330-second provider deadline. The existing Ghidra 12.1.2 project reopened
read-only and recovered the selected functions. Its private evidence and
decompiled output remain outside this checkout. The task-owned REA process
and temporary root were closed, and the original project was unlocked.
This checkpoint used no running CAD process, made no production reader
changes, and retains the warm-body guard.
