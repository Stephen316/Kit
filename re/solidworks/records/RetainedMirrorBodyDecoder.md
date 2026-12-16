# Retained mirror-body decoder findings

Status: confirmed for bounded source-only research decoding; production conversion and target application acceptance remain unestablished.

## Scope and evidence

Task `SW-AUTO-PIPELINE-MirrorBody`, parent `SW-AUTO-PIPELINE`, owns the offline single-plane unmerged body-mirror recipe.
SDK revision: `4a5b2156bb94a93b696080f55a1436f877cd62a3`, selected from the existing runtime guard's FieldCycle configuration.
The original retained receipts and all other checkouts remain unchanged.
The first of 18 retained cases was the discovery set. The other 17 cases were not inspected while deriving the grammar.
[Retained evidence](../../automation/Acceptance/RetainedMirrorBody/Retained.json) records all 72 source saves, capture-result identities, disjoint checkpoints, module hashes and comparison results.
This does not promote the broader mirror-family or historical four-case decoder task to complete.

## Exact-build loader authority

The retained `sldmodu.dll` SHA256 is `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, build 34.4.1.1011.
The integer-array module `sldmfcu.dll` SHA256 is `74b975941f288d9244c7968fb7bc7963ec15a56a20bc78d569df7ae6e1efc798`.
Addresses below apply only to those exact modules.
Ghidra 12.1.2 read the retained model project with `-readOnly -noanalysis`; generated function definitions were discarded.
The MFC module was imported into a separate private project with analysis disabled. No vendor application or API ran.
Vendor modules, analysis databases, and decompiled listings remain outside the repository.
[Loader authority](../../automation/Acceptance/RetainedMirrorBody/LoaderAuthority.json) retains their digests, addresses and independently authored probe digests, without distributing vendor listings.
The attempted offline REA CLI was unavailable because its npm cache entry was missing (`ENOENT`). Existing exact-build Ghidra analysis supplied the loader authority.

| Record or member | Confirmed grammar or meaning | Authority |
| --- | --- | --- |
| `moAtomFeature_c.f400` | signed i32 count, then pairs of u32 key and u32 value; a DWORD-to-DWORD map, not object references | base serializer `0x4bb0a3b0`, native `su_CMapDWORDToDWORD` reads and writes |
| `moMirrorSolid_c` | inherited `moBodyFeature_c`, followed by the modern field sequence previously recorded in `MirrorSolidOwnedFields2026.md` | vtable `0x4cfebdc0`, slot 5 serializer `0x4bb17a70` |
| mirror virtuals | byte offsets 1000/1016/1208/1216 point to feature XML serialization, native node ID extraction, concept LW serialization and concept resolved serialization | pointers `0x4bb29940`, `0x4c03c4e0`, `0x4c1783a0`, `0x4c179160`, matched exact exports |
| `f848` | selected seed body reference array | `getSeedBodies`, `0x4bce9ba0` |
| `f9c0` | merge flag, serialized i32 | `getMerge`, `0x4b3957f0` |
| `f9bc` | knit flag, serialized byte | `getKnit`, `0x4b3957e0` |
| `f9a8` | original surface/plane wrapper | `getPlane`, `0x4b2899d0`; plane resolver `0x4bceabc0` |
| reflection | plane reflection derived from the resolved datum, with cached plane fallback | `getMirrorXform`, `0x4bce9450` |
| `moCompSolidBody_c` | inherited component reference, face reference, i32-counted integer vector, three i32 fields | constructor `0x4b7e85e0`, primary vtable `0x4ce907f0`, slot 5 `0x4bba5da0` |
| component body `f104`,`f100` | saved body atom ID and face node ID | store branch obtains `getAtomId` and `getNodeId` before writing |
| `moPlaneRef_w` | existing proven plane-wrapper base, point, normal, transform and point | constructor `0x4c3055a0`, primary vtable `0x4cf4f048`, slot 5 `0x4c271fa0` |
| `moMatrixIndexHelper_c` | two embedded `suObArray` containers, then i32 | prior constructor/serializer authority, `0x4c270110` |
| `suUIntArray` | i32 count, i32 allocation growth, then `count` u32 values | exact MFC export `0x3b761050` |

The modern mirror sequence is restricted to the existing ordinary version-19000 part context.
The linked model/header/manager context is checked before reading; research extensions do not patch global SDK grammar tables.
Every resolved root, nested record, manager suffix and trailing-byte boundary is consumed by the ordinary typed reader plus these extensions.
No byte-skipping fallback or guessed suffix framing is used.

## Source-only semantic rule

The source atom comes from the explicit mirror `f848` component-body reference and its saved body atom ID.
Its `f12c`/`f130` feature identity must identify an extrusion root that actually owns the same atom in `f528`.
The output atom must be owned by the mirror, be distinct from the source, and agree with the mirror's `f400` output-to-source map.
The helper's body reference must share the selected face reference and body identity.

The plane wrapper's actual component-plane feature reference identifies a reference-plane root.
Its default datum point/normal must agree with the wrapper geometry and mirror plane cache.
For unit normal n and point p, the reflection is `R = I - 2nnᵀ`, `t = 2n(n·p)`.
The API matrix's scale is 1 and the final padding is zero.
Native names are returned only after these reference and geometry checks pass.

## Refuted hypotheses

- Treating `f400` items as object references consumed only two bytes per small reference and corrupted every later field.
- Treating `f400` as a single integer per item also misaligned the plane cache. Each map item has two words.
- Treating `suUIntArray` as an MFC compact count misaligned the helper and flags.
- Treating its header as one 64-bit count parsed the zero-growth controls, but the exact loader proves two independent 32-bit words.
- A historical serialization address map does not substitute for the exact-build vtable. One old base address identified an unrelated function here.

## Actual verification and limits

The source callable receives only native source bytes. The verifier decodes before inspecting retained native observations.
Two deterministic reads agree for each archive. The native receipts independently confirm selected body name, owning seed, original plane, options and reflection.
Five altered-source variants are refused. Renaming feature, seed, datum and body names preserves decoding.
The runtime audit denies process launches, sockets, dynamic library loads and vendor automation imports during source decoding.
All comparisons use `OperationFields.Retained(row, observer=...)`; receipt and bundle checks remain intact.

The corpus varies seed width, save pair and display units, but does not independently vary mirror plane or merge/knit mode.
Only this retained recipe is qualified by this offline report. The output is research metadata, not a production `CadDocument` projection or native writer.
No new vendor loadability, geometry acceptance, editable conversion or complete-format claim is made.
