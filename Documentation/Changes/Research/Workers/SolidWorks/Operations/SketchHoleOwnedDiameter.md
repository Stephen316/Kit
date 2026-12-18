# SOLIDWORKS sketch-hole owned diameter

`SketchHoleDiameterSpec.Extract(raw, native_object_id)` returns `diameter_m`, `diameter_mm`, the circle radius and the exact scalar provenance for one simple hole. `Project(path, source_sha256, native_object_id)` adds a source pin and provisional status. Both calls consume the typed sketch visitor supplied by `HoleTypedSupport.ReadSketch`.

The visitor checks the numeric hole and profile identities in the nested `moSketchHole` ? `moProfileFeature_c` ? `sgSketch` records. The diameter reader follows the single `val_g1` dimension to `sgCircleDim.f28.f58`. The diameter branch has `f80=15` and `f90=2`. A local `sgArcHandle` must select the only closed circle and the radial display handle must reference the same sketch and value row. The length parameter's `f58` double and zero `f68` flag determine the source scalar span. The circle's native centre and seam supply an independent geometric check, and the radial display value is outside the scalar read. The rule holds alternate sketches, dimensions, branches, and owner disagreements.

## Loader evidence

In `sldmodu.dll` build `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, the `sgCircleDim` serializer is `0x4c59ccb0`. Its active and inactive operand archive calls are at `0x4c59cda0` and `0x4c59cdac`. The arc handle serializer is `0x4c5858a0`, the radial dimension handle serializer is `0x4c834da0`, and the display serializer is `0x4c82fe00`. The `moLengthParameter_c` serializer writes `f58` at `0x4c175c42` and restores it at `0x4c175cb2`. The verified flag-zero branch locates the scalar from its own parameter boundary. The observed offsets `16237` and `16567` are verification data. No file offset or sample diameter appears in the decoder. The nonvendor static fact summary has SHA-256 `57e60bc5b15e9aa62c1fed3513b112164461856e82f4367f3f7653f23c336c84`.

## Verification

Replayed 40 previously reopened archives from eight disjoint, training-owned `hole-simple` cases, including six untouched cases after the two derivation cases. Both pinned SDKs matched 16 distinct diameters from 6 to 8 mm across 32 blind and eight through-all archives. The native hole diameter getter, native driving sketch dimension and native circle radius agreed with the source scalar. Independently deriving diameter from measured removed volume and bore length agreed within `5.3e-14` mm. Wrong source and owner pins, a wrong radial display row, and a scalar that disagreed with its circle were refused. An altered in-memory display cache left the diameter unchanged.

- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `75fb9a133f4f2df7a10eb8e8d363dca9dca9ec71a121069577da8c977910008d`.
- Frozen reader proof SHA-256 `9cd03c9f0f438a433f7b0a7b13d28c7eefb81d5323177df219c417282cb9abe1`.

Fresh independent qualification, registry publication and target CAD acceptance are open. This task made no vendor calls.

[Typed hole sketch visitor](../../../Holes/TypedHoleSupportReference.md), [owned hole depth](SketchHoleOwnedDepth.md), and [radial display value copy](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Sketches/SketchHoleDiameterDisplayCopy.md).
