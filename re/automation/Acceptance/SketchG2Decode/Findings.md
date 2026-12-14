# Shared saved sketch dimension prerequisite

Task `A08c-SketchG2` is investigating. No production grammar change or native recapture has occurred. All fourteen qualification cases remain decode-unresolved and nonportable.

## Bound source and evidence

- Reader baseline: `fef053f7d7ff3f09fb457c9d734ae4b937fe6042` (PR #497).
- Native producer: `3ccf169f7d94b8e9d2556c1e855678ab46a86d8f`.
- Native audit: SHA-256 `2062c1afeab518f2acc6511008cb8dcda6675bce50166ea0eaec85662e8e4b0a`.
- Read-only classification of all 62 archive hashes and their pipeline document/result bindings: `Classification.json`, SHA-256 `e1278878099764feacfae12af3ce0ec5f6bb83b2df43a85281959d1c4f0e2ad0`.
- Strict two-control reader receipt: `SketchG2StrictProbe01.json`, SHA-256 `63490d447a188cda6df6612f13478468a1f5dab61759539b3ef2edd4a5fe0cca`.
- Task-owned receipts are retained under `D:/KitRuns/Pending14Decoder20261205` and are not runtime inputs.

## Observed classification

| Recipe | Cases | Archives | Additional known finding |
| --- | ---: | ---: | --- |
| P02 | 2 | 10 | No newly isolated projection defect |
| hole-simple | 2 | 10 | Four inch archives retain grouped dimension ambiguity |
| move-body | 2 | 8 | No newly isolated projection defect |
| shell | 2 | 8 | Manufactured absent termination metadata; separately held shell-only repair |
| chamfer-angle-distance | 2 | 8 | Manufactured absent termination metadata; PR #497 |
| scale-body | 2 | 8 | Scale grammar exclusively owned by `A08c-ScaleBodyDecode` |
| fillet-constant | 2 | 10 | No newly isolated projection defect |

Every document retains structural/native-only/portable-semantic obligations. All 62 also retain the native comparison nonmatch for the generated `Exploded Views 19` reader label and the part-text-properties manager diagnostic. Those records are not deleted or treated as solved by this task.

## Strict whole-reader boundary

The unmodified reader was invoked through `ReadNativeLink(..., ConfigId=0, ReadSource=True)` on hash-verified immutable archives.

- Circle control `50f663a9589a5d9892940fab13a4b59a7aa6963f2c6a7a39ac0f6d537a19a300` parses. This does not establish portable qualification.
- Fillet control `8465a7d176150c80051b8ec18721bcfc3d77a552523a2487c71f3ace833ee4f5` refuses `alternate sk.sgSketch.FUN_4c5a0f00 val_g2` at resolved-stream offset 7410, inside `moProfileFeature_c`'s `pd_f80` sketch and its embedded `dims` array.
- The independent scale investigation records the same strict refusal before reaching `moScale_c`. The shared sketch prerequisite is owned here; the scale suffix is excluded.
- Initial basename path resolution failed before archive parsing. The corrected probe resolves the exact source SHA through the pinned native audit map. Both the failed setup receipt and corrected result remain retained.

## Training and held-out split

Before inspecting raw dimension bytes or modifying grammar, training is limited to the first circle and first fillet case. The second circle source `014bb324045655cf80f2529ea03381a282aac7000a0514cbb78cb0274f0db0d9` and second fillet source `97e40f959e2e41c3654266dd17b66dd5cb363c5a58f4ecb3c2008847a77b6d5a` are reserved for held-out grammar checks. Their existing published metadata classification is distinct from raw grammar inspection.

## Initial unknown and stopping condition

The historical serializer map belongs to `sldmodu.dll` build 33.5, SHA-256 `6085754634f46ad2be29829548103eec2e38f8e789c7039468c5f7eaa96e28ca`. The native controls were authored with build 34.4.1.1011, whose installed module SHA-256 is `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`. Historical addresses cannot silently become current-host authority.

At the initial strict refusal, the array element type, class schema, inherited body and version/context gates were **not found**; they require recovery of the corresponding exact-host loader path and reconciliation with authentic record spans. The existing strict failure remains active. A plausible class name or byte pattern is insufficient authority to replace it.

## Exact-host loader progress

The existing read-only `LinkedAtomOwner` project was independently bound to the current `sldmodu.dll` SHA-256 inside the Ghidra script. Its old-looking directory name does not identify an old binary.

RTTI primary-vtable slot 5 crosschecks the exported current `sgSketch::Serialize` address `0x4c58f790`. The same checked RTTI mapping identifies `sgValG2Dim` slot 5 at `0x4c59d120` and its `sgValDim` base at `0x4c59cb20`.

The first large-serializer query timed out and produced no decompilation evidence. Headless exit zero did not mean script success; the script error is retained separately in `LoaderQuery01.ScriptStatus.json`.

The smaller query completed both target functions in 15.47128 seconds. `LoaderQuery02.Receipt.json` retains the exact script SHA-256 and per-function completion. Read/store authority establishes the following **partial** rule, pending the inherited base, actual counted-array caller and corpus spans:

1. The ordinary `sgValG2Dim` extraction wrapper at `0x4c57c2a0` calls `ReadObject` with its exact runtime class. The database-stream branch is separate and outside scope.
2. The body calls the `sgValDim` base first, then reads two `sgEntHandle` objects.
3. Current-generation data contains four unsigned 16-bit words at members `0x180`, `0x184`, `0x1b8`, `0x1bc`; these have explicit historical version gates.
4. Member `0x1b8` has a loader zero-to-one runtime fixup. A reader must retain the original wire word rather than silently replace it.
5. The modern suffix then contains a `sg3DPlaneHandle` object reference and a restored vector. Unsupported non-null plane classes remain refused.
6. An obsolete unsigned 16-bit word exists only for `0x2f79 < version < 0x2fa0`; it is absent at measured generation 19000.

`LoaderAuthority.partial.json` retains member offsets, widths and gates in task-owned D scratch. Private vendor listings remain outside every checkout and are not publication artifacts. No source grammar has been modified. The next prepared query targets the small inherited base and actual wrapper callsites; a research-only header probe will keep the existing concrete-class refusal active.



## Concrete source header and inherited base

`LoaderQuery03.Receipt.json` records three successful process steps in 18.9555218 seconds. The actual source header at resolved offset 7410 is **`sgPntPntDist`, schema 1**, inside an array whose retained count is `ng2=2` (`ng1=0`). The research probe changed only the in-memory array-element traversal after the wrapper's `ReadObject` authority was established. It added no concrete class/schema/body admission, and the original `CheckBodyMut` correctly refused that concrete class before body parsing. Production files and the original archive stayed unchanged.

This refutes assuming the concrete wire class is plain `sgValG2Dim`. The subclass relationship and its own serializer must be established before choosing a rule.

The exact-host `sgValDim` base at `0x4c59cb20` calls the inherited `sgDim` serializer. For the measured generation 19000 it reads the `0xa0` unsigned 16-bit word and, when nonzero, its transform; its store branch agrees. This matches the already existing saved common-base field program. Historical gates are `version > 0xbaf` for the word and `version >= 0xbf2` for the word-conditioned transform. Earlier base variants remain outside the proposed admission.

A bounded executable-byte search found no direct `E8` calls to the exported `sgValG2Dim` wrapper. This does not prove that the array is absent, that no indirect call exists, or that inlining is the cause. The next prepared metadata query locates runtime-class references and checks concrete-subclass RTTI; only an instruction-validated caller can establish the counted-array loop.

## Completed bounded record/reference chain

The exact-host counted-array helper `0x4c59efa0` reads an unsigned 16-bit count followed by that many non-null `ReadObject(sgValG2Dim)` objects. The actual `sgPntPntDist` class derives from that base and shares serializer `0x4c59d120`; it has no extra subclass wire suffix. `moSkDimHandleValG2_c` shares serializer `0x4c834da0` with the existing common/radial handles, so its bounded reference alias reuses the established common layout without modifying any validator or class whitelist.

The final formatted production check, without context overrides, read four complete point-distance records and four complete reference handles across the training and held-out controls. The circles remained parsed; both fillet graphs stopped at `Fillet_c` schema 1. This is the next independent feature grammar, outside the point-distance scope.

The fresh pinned-baseline/candidate SDK comparison covered 64 authenticated inputs and preserved complete document bytes, independently recomputed semantic digests, every unresolved finding, native comparisons and cold-mode results. Typed traversal advanced in 46 inputs, with 92 complete distance records and 92 handles. Six crafted linked-stream refusals and two authentic unknown-code controls are retained. The corrected refusal expectations name the actual earlier guards; neither correction changed production code or relaxed admission.

Raw final seal: `D:/KitRuns/PointDistancePreservation20261205/FinalPreservationReceipt.json`, SHA-256 `f15967b003f2b57472429c50389f23d8f48db6448e9aae50b88dec919b22446a`. The initial combined command remains exit 1 / 103.3928072 seconds; both SDK stages and all equality checks had completed before the fixture diagnostic assertion failed. Final sealing checked exact SDK source fingerprints and original database/result hashes without redecoding. `ProcessProof.json` contains scrubbed publication evidence and the full failure sequence.

No capture, native API call, store mutation, status normalization or portable qualification occurred. All fourteen source cases remain unresolved. The inherited/common unsupported branches, cold route, other generations/classes and non-null planes still refuse. Static independent review of the seven production paths and the handle alias reported no actionable finding; it was not execution or broad semantic acceptance.


## CI metadata repair

The CI naming repair renames only the helper and its module from `PointDistanceRules` to `DistanceRules`; a syntax-tree comparison verifies that declared substitution against runtime `5886b8f384b2c4e1d92af6c5b0d4a3c904bec51a`. A fresh real reader process then repeated all four training and held-out controls: both circles parsed, four point-distance records and four reference handles completed, and both fillets retained the next `Fillet_c` refusal. The 64-archive preservation proof remains bound to the earlier runtime and was not rerun or relabelled.

The unchanged planning generator rebuilt all nineteen views from exact committed LF input blobs with process-local UTF-8 enabled. Its check passed. Only four generated files differed; three inherited/current source hashes were stale. The fixture-formatted Links input is 156951 bytes, below the unchanged 160000-byte limit. The remote generated-budget check remains required and was not executed locally.
