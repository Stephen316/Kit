# Regenerate the saved straight-line Boss partition

`capture_saved_partition(payload, source_link)` validates one active world solid and its
actual configured atom, producing Boss and retained marks. It extracts the typed persistent
tracking and appearance state from the bounded save. Face tracking binds to an independently
measured oriented cap or to the actual profile line. The unchanged model record keeps exact
source profile and depth words. The public writer is not connected to this research API.

`generate_saved_partition(generated_link, state)` uses the resolved Front loop and blind
depth to generate the analytic boundary. It generates the XMT world, topology, geometry,
attributes and rollback through the existing #121 prism allocator. It reconstructs
`FACE_ID_2001` from the cap or line identity, actual Boss and typed creation epoch and
face ID. `BODY_MATCH`, `ATOM_ID_2001` and `LAST_BODY_MODIFYING_FEATURE_ID`
use the actual linked feature and configured atom. Update stamps, exact colour and
translucency preserve the admitted state. It accepts no source node list, node offsets,
opaque payload or recorded writer instructions. The active indices are newly allocated.
The three retained marks have newly generated rollback rows. The strict rollback reader
applies both transitions to the empty prior worlds.

Run the reproduction with the #121 SDK and research prism tooling from exact
`9e622542ab662366a47eb45f7b4761c2e5682694`. Discovery and depth refer to disclosed
Discovery01 `NoOpBefore` and `DepthContrast`. Warm refers to disclosed Discovery02
`NoOpBefore`.

```powershell
python -I -B re/solidworks/WriterResearch/SavedLineBoss/VerifySavedLinePartition.py --reader <pinned-121-checkout> --discovery <Discovery01/NoOpBefore/Prism.SLDPRT> --depth <Discovery01/DepthContrast/Prism.SLDPRT> --warm <Discovery02/NoOpBefore/Prism.SLDPRT>
```

| Input | Generated partition | Volume |
|---|---|---:|
| Discovery01 NoOpBefore | 5,267 bytes, `3bf94d7e3858fc2d7efd35b5889ce1483ab0b99e84afef789232fd30cc056810` | 9,673.9185 mm³ |
| Discovery01 DepthContrast | 5,272 bytes, `7d6d40de76ee1f887858a1e2343e9b15e4202774d9da7d184ae388917a6bb100` | 15,528.4805 mm³ |
| Discovery02 NoOpBefore | 5,271 bytes, `0648113517a5b6022c8e75b58a5afafc96fcfd1c57ad0058617e2092af41691e` | 9,673.9185 mm³ |

Two generation runs agree for each input after Config and ResolvedFeatures are generated
and read into separate objects. The source and generated partitions have different physical
bytes and the same typed tracked faces and body, seven faces, 15 edges, 10 vertices, and
marks 7→3→1. The depth change retains the source’s separately allocated face and body
identities and yields the expected volume. Guard checks refuse a foreign body tag, a
different depth and duplicate face binding. The API accepts supported typed saves by
structure. The three source digests appear only in the verification tool.

The #121 attached-prism constructor has [native lifecycle evidence for fresh models](../../records/SdkPrismPartition2026.md).
These saved-source partition outputs still need native first-open, edit, restore, save and
fresh reopen measurements in a complete generated container. Ancillary cache consumers
did not run in this proof. Current #440 also lacks the #121 prism builder, typed rollback
application and attribute registry dependencies in its runtime tree. The standalone
research command declares those dependencies explicitly. Held-out evidence remains sealed.
