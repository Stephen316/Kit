# Circular Boss distance display and sketch-plane start

`DistanceDisplay.py` serializes the first `moDisplayDistanceDim_c` in
the measured generation-19000 ordinary forward Front-plane circular
route. It uses the actual Boss and support objects and the Boss's
editable depth name and value. The presentation inputs carry a
separate persistent dimension identity, model-space anchor and
signed annotation witness. The draft carries document settings.
The writer allocates the display, handle, parallel-plane driver,
length/name and favorite through the live compact map. It generates
both stored depth copies from the editable length. A different
support with identical geometry cannot authorize the display.

The typed #121 `ResolvedDims.py` grammar reaches the complete outer
display and its nested driver. Existing [P03 display construction](../Display/Boundaries.md)
supplies the common presentation fields. The first circular display
defines its class rather than referring to an earlier one. The two
arrow words and drafting-standard word are explicit fields. The five
curve controls use arrows `1,1` and standard `0` where the earlier
P03 lane used `0,0` and `4`. The common [ignored foreshortening matrix
word](../DisplayBaseFields.md) is normalized to zero. This is the only
byte difference in any of the five isolated generated displays.

| Source | Complete display | Exact enclosing start continuation |
| --- | --- | --- |
| D19 annulus | `[12042,13863)` | `[13863,13964)` |
| Control circle | `[10005,11826)` | `[11826,11927)` |
| D01 small-radius circle | `[9987,11808)` | `[11808,11909)` |
| D20 disjoint circles | `[12261,14082)` | `[14082,14183)` |
| D21 eight disjoint circles | `[27105,28926)` | `[28926,29027)` |

D19's handle starts at 12626, its parallel distance starts at 12759,
its active parameter at 12795 and its favorite at 13425. Its sole
normalized word occupies `[13581,13585)`. The display construction
hash is `7e0166b426315a70b2795b09ce4041ea0d2f44c370b232f910a98d81ee5512fc`.
The 101-byte start continuation matches all five sources with SHA-256
`f47cd6a45591531b7ead2aea355f3d72327569b3ee16ccbb34d8b49e7a210e31`.
It stores the actual profile-plane start and an explicit raw `f128`
merge request. The five curve saves store `f128=1` even on the first
terminal feature with a newly created body. P03 stores zero. Raw
merge intent cannot be inferred from newly produced body semantics.
The outer return and empty resolved footer match `[13984,14000)`
exactly in D19 and match the corresponding ends in the other cases.

The alternate fixture changes the persistent dimension ID, length,
name, anchor, witness and archive allocations. The ordinary reader
primitives read back the generated driver and both cached copies,
applying the circular arrow policy at its typed boundary. The
rectangle route's combined depth reader rejects those arrows. The
verification also refuses a foreign Boss, same-geometry foreign
support, off-plane anchor, or wrong end slot without changing output.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyDistanceDisplay.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --radius $d01Archive --eight $d21Archive --reader $pinnedPr121Checkout
```

Each input archive and its resolved stream are independently pinned.
Two fresh runs produced identical JSON plus LF with SHA-256
`d08b10f172b0bd85e764ced7a1716ceb098e181a59eef6c2b33e7d5bfe669501`.
`VerifyBlindBossRecords.py` retains its earlier report hash.

## Remaining resolved fields and native measurements

The annular composer still lacks a complete resolved preamble, default
entities, profile/frame envelope and complete `U1` radial presentation
between the bounded sketch, constraint and region records. The
[inherited Boss base](BossBase.md) covers the state before the roster.
The [terminal sequence](TerminalSequence.md) closes the partition
bridge `[11921,12001)` and joins the proved later fields in one
allocator. The 20-byte typed end-property record `[13964,13984)` still
needs a source ownership policy. `DelInitFace` and `KnitRes` differ between
equal-depth D19, D01, D20 and D21, and no depth default is justified.
The whole-sketch versus shaded-region selection, general companion
predicate, and exact enclosure extrema from portable geometry remain
open. The caller supplies distance anchor and witness explicitly. This
scope derives no default placement from the body or surrounding sketch.

Freeze a new ordinary Front annulus and native fresh reopen before any
edits. Make two independent saves from that baseline. For the first,
move only the displayed Boss depth annotation horizontally by
7.4375 mm in its display frame and retain exactly the same depth and
profile. For the second, change only depth from 11.731 to 17.3125 mm
without dragging or selecting text. Capture API annotation positions,
filed `f80/fa0` anchors and `f8b0` witness, both `fad0/f5b0` copies,
the arrow/standard settings, `f128`, and all five signed end fields
with the owner path through the reopened feature. Include unchanged
rebuilt control and preserve the separate held-out archive. A text drag
may change position while leaving the driver and its two scalar copies
alone. A depth edit may change oriented references and scalar copies
while preserving authored placement. Neither distinction is inferred
from an existing same-depth archive.

## Full archive delivery boundary

The D19 source has the following members. This tranche generates only
the bounded `Contents/Config-0-ResolvedFeatures` spans above. Every
other member still needs an end-to-end generation or preservation
decision for annular delivery, including a reason and native evidence
for any optional member.

| Purpose | D19 members remaining outside a complete annular writer |
| --- | --- |
| Core archive and configuration | `Contents/Definition`, `Contents/CMgr`, `Contents/CMgrHdr2`, `Contents/CnfgObjs`, `Contents/Config-0`, `Contents/Config-0-ModelHeader`, `Header2`, and the remaining portions of `Contents/Config-0-ResolvedFeatures` |
| Geometry and display | `Contents/Config-0-Partition`, `Contents/Config-0-LWDATA`, `Contents/DisplayLists`, `Preview`, `PreviewPNG`, `_DL_VERSION_19000/DLUpdateStamp` |
| Save history and document metadata | `Contents/CusProps`, `ModelStamps`, `_MO_VERSION_19000/Biography`, `_MO_VERSION_19000/History`, `[Content_Types].xml`, `_rels/.rels`, `docProps/Config-0-Properties.xml`, `docProps/ISolidWorksInformation.xml`, `docProps/OpenTime.xml`, `docProps/app.xml`, `docProps/core.xml`, `docProps/custom.xml`, `swXmlContents/Features`, `swXmlContents/KeyWords` |
| Other document and integration members | `Contents/3DExperienceExchange2`, `Contents/3DExperienceExchange_ConfigHeader`, `Contents/PMISemanticDataDB`, `Contents/OleItems`, `Contents/eModelLic`, `OleItemInformation/OLE_Item_Data`, `SwDocContentMgr/SwDocContentMgrInfo`, `ThirdPty/Animator`, `ThirdPty/CMMotionLoadMapU`, `ThirdPty/CM_MOTION_LOAD_1`, `ThirdPty/SWA_Schedules`, `ThirdPtyStore/VisualStates` |

Independent history, visual-state and animation payload ownership is
still open. No CAD or held-out files were used in this increment.
