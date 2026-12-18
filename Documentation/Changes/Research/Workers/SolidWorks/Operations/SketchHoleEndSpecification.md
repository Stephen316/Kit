# SOLIDWORKS sketch-hole end specification

`SketchHoleEndSpec.Extract(raw, native_object_id)` reads the signed little-endian first ending (`f0c`) from the simple hole's typed `moEndSpec_c` record. Code `0` means blind, and code `1` means through all. The result names the owner, profile, stream, class schemas, record bounds and exact four-byte field. `Project(path, source_sha256, native_object_id)` provides a source-pinned provisional observation and a hold on mismatched or unsupported input.

The supported scope is generation `19000`, one final schema-1 `moSketchHole` graph root, one local child sketch, and the forward, undrafted simple end modes observed in `hole-simple` controls. The decoder parses every earlier graph root to resolve the end-spec class slot. It requires the hole root to begin exactly at the end of those roots, finds a single use of that class tag after the child sketch begins, and parses the end record up to the exact extrusion and stream trailer. The blind branch must contain the typed depth parameter object. Through all must carry code `1` and a null depth pointer. The keyword dimension roster does not participate in this decision. The decoder holds hole wizard classes, ambiguous owner/tag use, alternate end modes, directions and external/second-side references. Broader feature sequences require a complete sketch-hole body grammar.

## Loader evidence

In SOLIDWORKS `34.4.1.1011`, `sldmodu.dll` SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, the `moSketchHole` virtual serializer at `0x4bb1e670` invokes the extrusion base serializer at `0x4bb10930`. That base writes and restores the `f818` node at `0x4bb109cd` and `0x4bb10a67`, then processes the `f838` double and `f810` word. The `moEndSpec_c` virtual serializer at `0x4bb0f540` writes the first end word through the archive call at `0x4bb0f647` and reads it through the call at `0x4bb0fa37`. The `f0c` word begins at byte `+18` from the measured two-byte class reference tag. In one retained metric pair the record starts at `23847` for blind and `23873` for through all. The class reference is resolved from the current source map, so its slot and offset are never copied into the decoder.

## Verification

Replayed eight token-disjoint `hole-simple` cases and 40 archives using read-only exposure preflight and existing fresh-process native receipts from build `34.4.1`. Two cases established the byte contrast. The remaining six cases challenged that unchanged rule. Both pinned SDK revisions agreed with all retained native labels, 32 blind and 8 through all across 128 exclusively training-owned tokens. The existing SDK feature attribute reported code `0` even on the eight through-all sources. The process also rejected wrong source/owner pins, an unsupported native end mutation, a duplicate class tag and a changed stream trailer.

- Frozen reader proof SHA-256 `1d11817e4a5d729974e9fdffa17ba429d8a5f8c3b966e1618bfa8edec8adfd04`.
- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `000490303e83e27e9d6ae8c1c5b3d329b7736cbd746d26b181903ee3201be597`.

The challenge cases were training-owned and disjoint from derivation. Fresh independent qualification, registry publication and target CAD acceptance remain open. No vendor process was called for this replay.

[Sketch-hole end records extend past the feature name span](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Sketches/SketchHoleEndBeyondFeatureName.md).
