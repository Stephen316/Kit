# Regenerate the saved state of an ordinary SOLIDWORKS line boss

The offline constructor reads one version-19000 vendor-saved part with one
canonical Front-plane loop of straight segments, its single driving blind
boss and its owned Default configuration. It regenerates the headers,
configuration and resolved feature streams from linked typed state. It
preserves the original saved configuration, revision records, empty property
owners, exact depth, display-state settings, and the PMI association.
The header spatial fields derive from the typed profile and depth.
The exchange writer allocates its database pages again with the same live records.
The bounded configuration regenerates the two native zero-initialized model
members and encodes the sketch-block manager's UUID in Windows field order.
It verifies the actual empty manager map and its backlink. Unexpected
fixed-width fields or initializer values cause refusal. All four disclosed
no-op saves retain the same source UUID, so those saves provide no independent
evidence of fresh GUID allocation. This operation preserves a decoded manager
identity for unchanged-source writing.

[Loader authority for the fixed-width configuration fields](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/AssignedMaterialStreamReplay2026.md#nine-legacy-counts-three-physical-fields)

Use the research preparation script with the input digest and a fresh output.
The digest checks custody. The serializer selects supported inputs by their
linked structure. The two headers and their physical extent, the resolved
map, property state and model ownership are independently checked in the
disclosed discovery fixtures.

```powershell
python -B re/solidworks/WriterResearch/SavedPartHeader/PrepareSavedLineBoss.py --source <original.SLDPRT> --source-sha256 <digest> --omit-derived-cache-for-witness --output <new.SLDPRT>
```

All 31 reconstructed streams passed two deterministic offline runs on the
first and warmed no-op saves from both disclosed groups. Four other disclosed
controls retain the existing alternate-renderer refusal. The custom-text
contrast retains its populated-manager refusal. The generated discovery
archive is 24,553 bytes with SHA-256
`995888f08384f1afa9b525daea4fe4aeb465abf513b0f0229de51cda71474186`.

The discovery witness omits the physical partition, lightweight model data,
display lists and preview bitmaps. These omissions still require native
verification on this family. The separately generated warm partition reached
the typed kernel owner and rollback checks. The current public B-rep parser
refused its active section at missing vertex point. Its diagnostic remains as
evidence. The installed writer's measurement requirement stays in force.
This change provides a research candidate along with the exact source reader
improvement. Native discovery and held-out verification are separate gates.

[Typed source state verifier](../../../../../../re/solidworks/WriterResearch/SavedPartHeader/VerifySavedPartState.py)
[Saved partition findings](../../../../../../re/solidworks/WriterResearch/SavedLineBoss/SavedLinePartition.md)
