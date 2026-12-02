# Annular primary chooser and historical context

`PrimaryChooser.py` generates the version-19000 one-body annular
`f4a8` chooser from the actual Boss, configured output atom, historical
document, ordered selections and exact enclosure extrema. The two face
rows each contain their own wall, both end caps and two explicit empty
slots. The order and null positions are caller inputs. The allocator
creates each object and class, and the final pointer returns to the
enclosing Boss. The result exposes the allocated wall and cap identities
for the [repeated face aliases](ChooserAliases.md).

The first surface opens the `moFR_c` historical reference. Its
`moExtObject_c` uses the ordinary standalone `WriteExtRecord` fields.
The two `moCStringHandle_c` nodes carry the empty unnamed-file path
and actual historical document title. The historical configuration and
document saved clock come from the supplied model state. This branch's
file flags and modification clock are zero. The first and subsequent
selectors have their own producer ID and feature reference clock. The
three controls have different differences between the two clocks, so
one clock must never stand in for the other. The schemas `ExtObject.py`,
`ResolvedBody.py` and `ResolvedFeatures.py` in the pinned #121 reader
reach these fields independently. The [rectangle chooser store](../BossChoice.md)
supplies the shared face and bounding envelope evidence.

| Disclosed source | First selector | Historical file | Primary branch |
| --- | --- | --- | --- |
| D19 Annulus | `[11197,11385)`, wall 2 | `[11240,11373)` | `[11108,11697)` |
| Control Circle | `[9220,9409)`, start cap | `[9260,9393)` | first selector only |
| D20 Disjoint | `[11400,11589)`, start cap | `[11440,11573)` | first selector only |

D19 generates all 589 bytes of `f4a8`. The two face rows end at
11613. The bounds record and parent backlink end at 11697. The
generated branch SHA-256 is
`ddd43ac1e2f623475969b18d5921a6c1e4605ccfb6ac494b90ec3f18e1bc9fe4`.
The alternate model changes coordinates, order, archive allocation,
document title and configuration, and both clocks. Its first cap
round-trips the changed values. A foreign file with the same title,
foreign same-geometry producer and output, wrong configured body slot,
foreign wall, foreign enclosure and degenerate bounds are rejected
before the writer allocates any object.

## Bounding arithmetic

The pinned #121 discovery manifest includes independently measured
author and fresh-reopen body boxes. They agree on the three controls.
The verifier associates each measured box with actual chooser wall
occurrences by resolving their authored circle centres and requiring a
unique enclosing box before inspecting the saved centre. For all four
bodies the binary64 midpoint `(low + high) * 0.5` and scalar
`sqrt(dx*dx + dy*dy + dz*dz)` reproduce all four saved scalars bit for
bit. `hypot` disagrees by one ULP on D20 wall 1. This distinguishes
the measured expression from a merely numerically close norm. The
emitter receives actual body-bound low/high extrema and computes the
four output scalars. It never accepts a recorded centre or diameter.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyPrimaryChooser.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --reader $pinnedPr121Checkout
```

The discovery archives are pinned by [DiscoveryCorpus.json](DiscoveryCorpus.json).
Two fresh runs produced identical JSON plus LF with SHA-256
`9dd934183c55f375d7a89625e2077cf1a9559779436000d83874f552da9e0562`.
The previous `VerifyChooserAliases.py` report remains byte-identical.

## Explicit repeated companion

`write_primary_and_companion` adds the complete measured continuation
after `f4a8`. It requires an explicit request to repeat the actual
primary selection on the same Boss and body. It writes the `f4a0` word
and empty `f4b0`, then the `f4b8=1`, present `f4c0` and absent `f4c8`
branch. The allocator creates new face wrappers and a new bounds
object. The wrappers point to the exact earlier primary identities,
and the computed centre and diameter are filed again before the same
Boss backlink. A copied selection with identical geometry or a
foreign output fails before allocation.

D19 matches all 224 continuation bytes `[11697,11921)` with SHA-256
`d13b99eb12395db6bc8f11a447159cbffb1f8e7b393aeaee862c2286fe67fddf`.
Its companion body and bounds objects are 249 and 252. The direct
typed observations for ControlCircle and the independently authored
D01 radius discovery show the same branch and distinct repeated
bounds object. D20 and independently authored D21 have no companion.
Their distinct disjoint profile and multi-body ownership test the
absence contrast, but leave the branch selection predicate open.

The expanded verifier first freezes both additional source and
resolved-stream digests. D01 contributes one and D21 eight additional
body enclosures that were unused in the preceding derivation. All
nine match the midpoint and scalar square root from exact measured
extrema. D21 walls 3, 7 and 8 disagree with `hypot` by one ULP.
The author/reopen API enumerates D21 in different list order, so the
verifier compares the sets of exact boxes and binds each box to its
actual chooser wall before checking its fields.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyPrimaryChooser.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --reader $pinnedPr121Checkout --companion --radius $d01Archive --eight $d21Archive
```

The repeated fresh expanded report SHA-256, with LF, is
`3935f9c9cc399c8bd9dea09bd92abd0249cfe93e644cf974e3b7a17cbe0ce8b0`.
The preceding three-source verifier mode retains its original digest.

## Axis order and measurement freeze

For binary64 extents zero-origin `(3.719,5.173,11.137)` mm, left
association in `x,y,z` order predicts `0x1.a46eaa5b196c3p-7` m,
and the other two pairings predict `0x1.a46eaa5b196c4p-7` m. For
`(3.719,31.719,11.137)` mm, `x,y,z` and `y,z,x` predict
`0x1.1512d613de381p-5` m whereas `x,z,y` and `hypot` predict
`0x1.1512d613de382p-5` m. Together the fixtures distinguish all
three addition orders. Finite extents `1e307` and `1e-200` per axis
have representable mathematical norms, but scalar squares overflow
and underflow respectively. The research emitter refuses either.

For the next native comparison, author and fresh-reopen ordinary
forward Front-plane rectangular blind Bosses at zero axis minima
using exactly the two width, height and depth triples above. Capture
the exact parsed binary64 bounds, both typed chooser centre/diameter
fields, branch flags, face identities and owner backlinks. Recompute
every prediction from measured bounds. If the measured axis widths
round differently and collapse the prediction contrast, retain the
capture with that result before choosing another input. Separately,
the matched whole-sketch and shaded-annulus capture should read those
same fields before and after independent depth-only edits. Preserve
the archived cache if the source keeps stale values across rebuild.

Exact native extrema from portable sketch geometry, cache freshness,
the general companion predicate, named or external path profiles,
distance display and native acceptance remain open. No held-out
bytes or CAD processes were used here.
