# SOLIDWORKS boss two-direction depths

`BossTwoDirectionDepth.Extract(raw, native_object_id)` returns `first` and `second` depth rows for an ordinary boss extruded blind in both directions. Each row includes the metre and millimetre value, the persistent dimension identity, and the typed byte provenance. `Project(path, source_sha256, native_object_id)` provides a source-pinned provisional observation.

The reader resolves the requested `moExtrusion_c` root and checks its `moEndSpec_c` mode, two active ends, direction flag, and sketch-plane start. It uses the two separate display objects at `f818.f18` and `f818.f20`. Each display leads to its actual `moFeatureDimHandle_c`, `ParallelPlaneDistanceDim_c` and `moLengthParameter_c.f58`. The values must be finite, positive, and owned by different native dimensions with nonoverlapping display spans. The serialized parameter boundary supplies the scalar offset. Single-ended, midplane, offset, drafted and alternate-reference ends remain outside this scope.

In `sldmodu.dll` build `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, the `moEndSpec_c` serializer writes the two display pointers at `0x4bb0f660` and `0x4bb0f66c` and restores them at `0x4bb0fa51` and `0x4bb0fa5d`. The child `moLengthParameter_c` `f58` double is written at `0x4c175c42` and restored at `0x4c175cb2`. The standard flag-zero branch identifies its own scalar independently of the display cache.

Both pinned SDK readers matched 60 archived two-direction saves across six disjoint retained cases. Four cases challenged the same rule after the first two cases. The controls included 12 reversed extrusions and first/second depths of `10` or `10.5` mm and `5`, `8`, `36.6875` or `38.521875` mm respectively. Fresh-reopen native getters and driving dimensions agreed with the two byte-bound values. Independent signed bounds along the actual sketch normal matched both depths on every source. All 16 retained single-ended and midplane contrast saves held. The process refused incorrect source/owner pins and synthetic zero, negative and nonfinite second depth values. All 230 tokens were exclusively training-owned.

- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `ab3dc4441d74171ddee83558703da70a201b590b68ba7625a5c7529262d9d734`.
- Frozen reader proof SHA-256 `57d24b9c7e8984bc01d7a0d854136cc85c477d1826bf71db4be6066438567648`.

The retained native cases exercised asymmetric depths. Equal depths, alternate second end modes, independent qualification, registry publication and target CAD acceptance are open. This task made no vendor calls.

[Independent boss depth owner](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Bosses/BossOppositeDepthOwner.md).
