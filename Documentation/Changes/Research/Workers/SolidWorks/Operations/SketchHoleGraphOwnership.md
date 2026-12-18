# SOLIDWORKS sketch-hole graph ownership

`SketchHoleGraphOwner.Extract(raw, native_object_id)` returns the first end mode, conditional blind depth, exact field provenance, and the hole's root ordinal and archive bounds. `Project(path, source_sha256, native_object_id)` provides a source-pinned provisional result. The decoder parses actual graph roots until it reaches the requested `moSketchHole`. The root must own the child profile, a typed local face support and a bounded solid-body selector. Its `f818` member must own the schema-1 end specification. If the root is followed by another root, the decoder checks the following class tag and leaves the later feature body to its own reader.

For `sldmodu.dll` build `34.4.1.1011`, SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, the hole serializer at `0x4bb1e670` invokes `0x4bb10930`. That body reads `f818`, the `f838` double and `f810` word. The atom serializer at `0x4bb0a3b0` passes `f548` to `suObArray::serializePtr` at `0x4bb0abbc`. The two three-integer result faces share serializer `0x4bba3480`. The decoder uses the existing bounded face grammar and carries its exact encountered class and object allocations into the enclosing map. The remaining typed fields determine the end of the hole. No file offset or end-of-stream search locates `f818`.

The local parser holds missing or unresolved preceding roots, an unexpected schema, support outside the part, unknown end or direction modes, and malformed terminal or following-root framing. The existing final-hole source APIs remain available. This graph reader has no capture or publication path.

## Verification

The working and frozen readers each replayed 40 authentic saved parts across eight disjoint training cases and 128 tokens. The direct graph agreed with the fresh-reopen native labels for 32 blind and eight through-all controls. It also agreed with the original ending and owned depth on all 40. In the first blind metric save, the hole root occupies bytes `15057`–`25728` and `f818` occupies `23847`–`25716`. Wrong source/owner pins, an incorrect stream footer and a false extra root count were held. An in-memory additional root exercised the alternate boundary and preserved the original hole root and `f818` offsets.

- Working reader `9a69314af94f9a928fee8829eb5d3a48f636e751` proof SHA-256 `344b08f51eb5e3fc2ef134f65d62b3444d209809d3332ca9d2f2f4589745acaa`.
- Frozen reader proof SHA-256 `20c3e6a61b8b75e4705f101fe671261b7b0b596574959c30305dabbfb49c28ab`.

The retained native controls used a terminal hole root. A genuine vendor-saved control with a later modeling root is still required to qualify the nonterminal path. Registry publication and target CAD acceptance are open. This task made no vendor calls.

[Original end specification](SketchHoleEndSpecification.md), [owned blind depth](SketchHoleOwnedDepth.md), and [sketch-hole root boundary](../../../../../Gotchas/Research/Supervisor/CaptureGuard/Sketches/SketchHoleRootEndBeforeStreamEnd.md).
