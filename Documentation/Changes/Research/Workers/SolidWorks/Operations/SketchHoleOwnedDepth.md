# SOLIDWORKS sketch-hole owned depth

`SketchHoleDepthSpec.Extract(raw, native_object_id)` returns the bounded ending plus `depth_m`, `depth_mm` and `depth_provenance`. Its `Project(path, source_sha256, native_object_id)` wrapper returns a provisional, source-pinned observation. The existing `SketchHoleEndSpec.Extract` and `Project` outputs are preserved.

For blind holes the reader follows `moEndSpec_c.f18` into the owned distance display, its single feature dimension handle (`f850.o`), the plane-distance dimension (`ff0`) and its length parameter (`f28`). It reads the parameter's `f58` double and reports the chain of schema-1 object bounds and the exact eight-byte scalar span. It refuses overlapping or inherited owners, an alternate parameter branch, and depths outside the positive finite millimetre domain. Through all gives an explicit null depth and null depth provenance. A saved display copy, keyword roster or removed volume cannot supply the source value.

In `sldmodu.dll` build `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, the schema-1 `moEndSpec_c` serializer writes the `f18` display pointer at `0x4bb0f660` and restores it at `0x4bb0fa51`. In the same DLL the `moLengthParameter_c` serializer at `0x4c175bd0` writes `f58` at `0x4c175c42` and restores it at `0x4c175cb2`. The standard flag byte follows. A nonzero flag introduces a second value that the loader can substitute at `0x4c175d48`. The reader uses only the measured flag-zero branch.

The offline replay checked 40 fresh-reopen native records produced earlier by build `34.4.1` across eight disjoint training-owned cases and 128 evidence tokens. The six cases outside derivation confirmed the same owner chain. All 32 blind controls returned 5 mm. The independent cylinder calculation used retained seed dimensions and sketch area, hole circle radius and removed volume, and agreed with the blind scalar within `8.9e-14` mm. The remaining eight controls removed the full 10 mm thickness and carried no blind depth. Their native centre of mass also matched the independently computed value within `1e-8` mm. The archived parameter value starts at offset `24580` in metric saves and `24910` in inch saves. The reader obtains both from the parameter tail.

- Frozen reader proof SHA-256 `fe0d27707dd243ddcc48757a8883a4b0131f54e56579ad3383b90e4fda8758a0`.
- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `52f1e1635f2ec501c0c095826ef4947f36e65ccc6a94586335b679fbc504699a`.

In-memory edits to the exact scalar gave 2.5 and 7.5 mm without changing other bytes. Zero, negative and nonfinite values, and a depth that overflowed millimetre conversion, were refused. Native blind depth varied only in the synthetic parser checks. Fresh independent controls at distinct native depths, registry publication and target CAD acceptance are open. This task made no vendor calls.

[Sketch-hole end specification](SketchHoleEndSpecification.md) and [length parameter flag and scalar](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Sketches/SketchHoleDepthParameterTail.md).
