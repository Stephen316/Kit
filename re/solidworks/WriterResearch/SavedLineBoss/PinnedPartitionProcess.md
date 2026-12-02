# Saved straight-line Boss partition process

`RunPinnedSavedPartition.py` generates the warm partition of a separately produced
SOLIDWORKS core archive. The command consumes the original version-19000 source and
the new archive before a partition is added. Both must expose complete typed Config
and ResolvedFeatures graphs. The generator binds the source's typed tracking state
to the new core's actual Boss, configured atom, closed Front profile and blind depth.
It independently reconstructs the analytic solid, tracked faces and rollback.

```powershell
python -I -B re/solidworks/WriterResearch/SavedLineBoss/RunPinnedSavedPartition.py --reader <pinned-121-checkout> --source <original.SLDPRT> --generated-core <core.SLDPRT>
```

The offline backend requires PR #121 revision
`9e622542ab662366a47eb45f7b4761c2e5682694`. Its Git tree pins the SDK and prism tool
Python sources. The process checks the exact revision and tracked source state.
Imports are independent of any installed
SOLIDWORKS binaries or runtime. The process writes one JSON record to stdout.
`member_base64` encodes only the newly generated `stream`. The caller verifies the
decoded size and hash, the source and generated core hashes, and the two physical
payload hashes before adding the member through the ordinary container builder.
The process does not modify either input. Invalid inputs exit 2 without a packet.
The command has no source or generated archive allowlist.

## Reproduced discovery core

The vendor Discovery01 NoOpBefore source has SHA-256
`c979ed48249f02a254578bc31ab04365fca5bc61264325af7673406f0b12f246`.
The separately constructed #440 core is 19,517 bytes with SHA-256
`399a8860b77e41725013b672986e1a6295ae52369e065fc18138681380a835c2`.
Two independent processes produced identical JSON. They generated a 5,267-byte
partition with SHA-256 `3bf94d7e3858fc2d7efd35b5889ce1483ab0b99e84afef789232fd30cc056810`,
active SHA-256 `5e8e138a2ce309072d49bbdac3cfc692ab57e232a821fbd4e78e4c7cbb902e89`
and delta SHA-256 `4f023bc5c7954a15c8c006d31d1feafe73b5fc90e65757b0ebb833a9f392cd18`.
Supplying the same file for both inputs or substituting a checkout at another revision
exited 2 without a packet.

The #440 container builder emitted 27 clear members in a 24,924-byte archive with
SHA-256 `53d51d5d222649498a9c9769eb70dee52ea6d94cdeec8a1d223c2cba33cff04c`.
An independent parse retained every generated core member, and the #440 typed source
reader reached both linked graphs and selected/activation marks 7 and 3. Typed kernel
verification retained feature 32, atom 101 and body-match tag 1064, seven boundary
faces and 9,673.9185 mm³ volume. This archive is a research candidate. Final
presentation and auxiliary state, native lifecycle and held-out verification remain open.

## Public SDK dependency boundary

The installed public writer needs pure in-tree equivalents of the required #121
cap/line prism topology and closure allocator, owned attribute definition and value
registration, transmit writer and retained-mark/undo writer and validators. It must
consume the linked source and regenerated core graph at the normal writer boundary,
including the owner/identity guards in [saved partition generation](SavedLinePartition.md).
The isolated process and external checkout are research dependencies. Support must
remain guarded until the complete installed pipeline has independent native evidence.
