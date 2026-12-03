# Principal XZ and YZ offset-start source reads

The bounded reader admits an explicit OffsetStart on the original XZ or YZ datum for one full-circle, untapered NewBody with unequal two-sided distances.
The read-only marker remains in the neutral document. Native output and editable conversion acceptance remain open.

## Source evidence

The [native source campaign](../OffsetStart20261127/README.md) records the source authorship, API observations, independent driver edits, and restored saves.
The source groups are pinned at `1647204042fca11349eb62a4e495387204648c8b` and `c3a229ecfb1195447b9a532cc66dc975f77418b6`.
The previous [XY-only admission](../OffsetAdmission20261127/README.md) records the original non-XY refusal.

- **Confirmed source frame.** The selected datum, sketch UCS, owned DRMatrix, and extrusion normal agree. The saved XZ basis is +X, −Z, +Y. The saved YZ basis is −Z, +Y, +X.
- **Confirmed carrier roles.** The live and saved solids use world coordinates. The double-sided profile sheet also uses world coordinates and owns an explicit identity transform. The single-sided sketch sheet uses local XY.
- **Confirmed source geometry.** The signed start offset independently places the cap stations at `offset − second` and `offset + first`. World coordinates independently determine the centroid, bounds, and full mass tensor. The saved body and active journal must agree in the original coordinates.

The production reader uses existing typed record fields and the reciprocal ownership checks from the [framed draft proof](../DecodedPromotion20261127/DualFrameLive/README.md).
The source archives and their observations remain in the original research campaign.

## Deterministic replay

The clean reader revision `de19c73060bed5461883ad5f9efbdec9c32a5ed9` ran on Windows with Python 3.14.6.
Both receipts report SDK source SHA-256 `4c5de6e7ab6a061882b69cd9ea4df4c7fce12d695e680007abee3412b218ca18`.
The two offline CLI runs used the original pinned manifests and selected every asset, with strict decoding and no native verification request.

The [comparison](Comparison.json) records 139 strict reads, 2,780 passing checks, and zero refusals, partial reads, or errors.
All 109 XY neutral document hashes match the previous admission.
Each of XZ and YZ has 15 reads, for 30 new reads including 20 sealed holdouts.
The comparison covers source and receipt bindings, frames, parameter roles, sketch and feature ownership, material ownership, topology, and analytic measurements.
The holdouts share the generator lineage of the source campaign.

Run the [offline Fusion research reader](../../../Documentation/Tasks/ResearchCommandLine.md#decode-committed-inputs) on both manifests.
Use `Initial` and `Expanded` as the output directory names inside the run folder.
From the checkout, compare those outputs with the recorded native source observations:

```sh
python re/Fusion/OffsetFrames20261201/CompareReplay.py . /path/to/run /path/to/Comparison.json
```
