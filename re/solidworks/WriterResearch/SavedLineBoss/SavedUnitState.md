# Saved straight-line Boss model unit owners

The version-19000 ordinary part files document units at `moPart_c.f9b8` in the
lightweight section and separately files optional analysis units at `f9c0` in the
resolved section. A12b Discovery01 has a complete MMGS document table and an
absent analysis owner. Cold generation supplies an MKS analysis table and different
length and density format settings. For an unchanged saved source, both occurrences
are source state.

`capture_saved_unit_state(config)` accepts the complete linked typed configuration
graph. It checks the original graph owns each distinct row and the optional terminal
length override. The immutable result contains only the named scalar fields from
the known version-19000 schema. It holds no source bytes, positions, graph nodes, or
allocation indexes. `install_saved_unit_owners(root, state)` rebuilds both owners
on the newly authored part root before `WriteConfigMut`. Absent analysis units use
the normal null node and occupy no slot. The existing typed serializer allocates all
new nodes when filing Config and uses the resulting map when filing ResolvedFeatures.
Forms with density overrides, unclassified unit fields, or foreign row owners refuse.
The serializer preserves the scalar values. The user-facing meaning of every native
formatter member remains partial. See the [unit table field evidence](../../records/ConfigUnitTableSlice2026.md)
and [A12b exact sketch presentation contrasts](../../records/VendorBlindBossExactSketchPresentation.md).

## Exact offline checks

Run the following command using PR #121 at
`9e622542ab662366a47eb45f7b4761c2e5682694`. Discovery and depth refer to the
previously disclosed Discovery01 `NoOpBefore` and `DepthContrast` cases.

```powershell
python -I -B re/solidworks/WriterResearch/SavedLineBoss/VerifySavedUnitState.py --reader <pinned-121-checkout> --discovery <NoOpBefore/Prism.SLDPRT> --depth <DepthContrast/Prism.SLDPRT> --two-tables <ConcaveOwned.SLDPRT>
```

| Observed source | Owner | Config-0 range | Map counter | Generated SHA-256 |
|---|---|---|---|---|
| Discovery01 NoOpBefore and DepthContrast | `f9b8` | [925, 2412) | 8→43 | `8ee441542a076ae43137fc95cdd07f321de5364c4d06f6f2514b59db1a84c38d` |
| Discovery01 NoOpBefore and DepthContrast | `f9c0` | Absent | No allocation | Null pointer |
| ConcaveOwned | `f9b8` | [278, 1699) | 8→42 | `1faed4f6924ec416c0afe46260f545861861ae7a893063344d0254affe0723f3` |
| ConcaveOwned | `f9c0` | [19392, 20447) | 60→77 | `99cf5c6a939a6ffeb70775bb0eec9ef24230331e73c1f186d4673a32248af14e` |

The verifier checks new owner identity, bounded typed readback and matching allocation.
Changing only length precision or removing only its override changes output and the
independently read value. Four invalid field and ownership cases refuse. A separately
generated four-line editable Boss then consumes the captured A12b unit state as its
only saved-source input. Two runs produce
`e26fc93ba04ad0144550ebe6ac2581de079167f5eb68945b924fc50f2caadd87`.
Only Config-0 and ResolvedFeatures change versus the constructor defaults. The typed
reader reaches both maps (71 and 186), preserves the linked loop and exact driving depth,
and observes source-equivalent units. This composition exercises allocation and owner
handoff. It leaves exact five-line source generation, active partition and rollback,
and full saved presentation and manager state open. Native and held-out verification
remain pending.
