# SOLIDWORKS boss midplane depth

`BossMidplaneDepth.Extract(raw, native_object_id)` reads the authored total depth for an ordinary midplane boss. `Project(path, source_sha256, native_object_id)` returns a source-pinned provisional result. The result includes the exact owner and byte span of the full depth, the native end and reverse words, the derived half extent, and the two axial cap points along the actual sketch normal.

The complete generation-19000 active Config-0 graph must bind the native feature and its local profile. The end specification must use single end mode, first end condition 6, an empty second display, and an unoffset sketch-plane start. The sole local display at `moEndSpec_c.f18` reaches its own `moFeatureDimHandle_c`, `ParallelPlaneDistanceDim_c`, and `moLengthParameter_c.f58` double. This is the one authored total in metres. The two extents follow from half that value on each side of the typed profile plane. [Native direction-state evidence](BossDirectionState.md).

On `sldmodu.dll` build `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, the end serializer writes first condition `f0c` at `0x4bb0f647` and the forward and secondary display pointers at `0x4bb0f660` and `0x4bb0f66c`. The loader restores those pointers at `0x4bb0fa51` and `0x4bb0fa5d`. The live `f58` double is stored at `0x4c175c42` and loaded at `0x4c175cb2`, with its scalar location determined by the actual parameter record boundary.

Both pinned SDKs matched 48 retained saves from six disjoint native cases, with two cases used first and four reserved for challenge. The typed 10 and 16 mm totals agreed with the fresh reopen depth getter and its driving dimension. Independent native signed bounds measured 5 or 8 mm on each side in all three principal sketch orientations, and native volume divided by the reopened sketch area agreed with the total to within `4e-15` mm. The replay held all 18 blind and two-direction contrast saves, wrong source and owner pins, and five synthetic invalid depth or mode fields. All 200 exposure tokens were exclusively training-owned.

- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `b47a01a9a4aaaa94f2a92d95bd1ac5c7aa5c692640c2fcbbbe9af3b630f6681a`.
- Frozen reader `4a5b2156bb94a93b696080f55a1436f877cd62a3` proof SHA-256 `5273a8ce8b6f4f801868436e93c6bb5f7aa24d537e970afc14d75fc12a87e667`.

All retained controls used the forward direction word. A reversed midplane control, alternate support frames, independent qualification, and target CAD acceptance are open. This task made no vendor calls. [Midplane and two authored directions](../../../../../Gotchas/Research/Workers/SolidWorks/Extrusions/MidplaneSingleEnd.md).
