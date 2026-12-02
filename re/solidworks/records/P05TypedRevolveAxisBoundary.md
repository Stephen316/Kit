# P05 typed revolve axis and direction boundary

The linked research read resolves P05's selected construction line and
its signed axis. The public reader in #440 still returns
`NativeFeatureDefinition` with no axis selection on all seven original
P05 holdouts. The exact #121 public reader also retains that fallback on
the seven originals. The P05 sources remain reserved for verification.

## Frozen comparison

The original [P05 receipt](../../automation/PairedCaptures/P05/solidworks-c3d4361662e0/receipt.json)
pins seven archives and their native observations. All original reopens
report a type-10 axis and `ReverseDirection=false`. Their sketch data
independently records construction segment `[5, 5]` and its ordered world
endpoints. Two separately frozen SOLIDWORKS 34.4.1.1011 restores record the
selected object directly. The collector opens `IRevolveFeatureData2`
selection access, reads its actual `Axis` as `ISketchSegment`, then records
its ID and selector type. In each fresh reopen the selected object agrees
with the actual profile construction segment before and after rebuild.

| Direct native axis witness | Archive SHA-256 | Reopen receipt SHA-256 |
| --- | --- | --- |
| Partial restore | `bccef5109384751b7f106b4bec21ff2e7d8a7d2c44804fa6513306edea269205` | `c2d41f64cb8b25307494d04f5ee51fc9f3c5dfb5f9b4087684520baf5fd5827e` |
| Full restore | `d70891948a9a96355de9a6f2c8de4e1c429c2627bb422d83fbe15a879f3b4ab5` | `b81194f97ce15d259465fbd5460801754bca9a56891387009287bbc12995cace` |

The verifier derives the wire interpretation from independent source
records before applying it to the holdout. The private #121 resolved
registry binds schema 1 `sgPntPntHorDist` and `sgPntPntVertDist` to its
already implemented G2 base. The
[historical class registry](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/tooling/sw2026/serial/defs/ResolvedSketch.py)
records both as exact G2 subclasses. The three
[independently verified contour wrappers](AnnularLinkedTrimOwnershipEvidence.md)
allow the full resolved graph to close. No axis schema is added or
changed by this replay.

## Verified selected owner

- Revolution feature 34 contains the actual profile feature 26 in its
  typed parents. The revolution's `f830` is `moLineRef_w` and its `f58`
  is the actual `moCompSketchEntHandle_c`. The latter's component aliases
  the local part and its persistent profile reference equals feature 26.
- The selector's `f0f8` line handle selects row 5. Selector mark
  `f100=1` matches the geometry row's `sgLine.f08=1`. Its separate
  creation word `f0c=5` agrees with the native creation identity. The
  selector kind, wire row, permanent mark and COM segment ID occupy
  different domains.
- Both endpoint adjacency handles resolve to the selected line. The
  endpoints are rows 5/6 in the original baseline and rows 9/10 in the
  fresh partial restore. The same typed Top support maps ordered local
  points `(0, 0), (0, -20)` mm to `(0, 0, 0), (0, 0, 20)` mm.
  The raw and effective directions are +Z. All P05 samples have
  `moRevolution_c.f824=0`.
- The selected row has exactly one owned `sgLogG1Dim` line reference in
  the same sketch. Its actual selector resolves to row 5 and its code is
  17. This agrees with the captured native unary fix on `[5, 5]` and
  accounts for `sgLine.f20=1`. The meaning of `f20` as the entity
  reference count is independently recorded in
  [ArcDimensionReferences2026](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/ArcDimensionReferences2026.md).

The four independent #121 principal-plane discovery controls exercise
its existing public projection. All publish the actual sketch selection
and native reversal attribute. The Top forward and reverse controls have
the same ordered endpoints `(4, 0, 16)` and `(4, 0, -23)` mm and raw
direction −Z. Their effective directions are respectively −Z and +Z for
`f824=0` and `f824=1`. The positive angle parameter and selection
identity stay independent from reversal. The retained strict research
controls also reject foreign profile, wrong mark/index, a boundary line
selected as axis and additional unresolved axis relations.
[Principal reader and proof](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/OrdinaryRevolveSemanticOwnership2026.md)

## Exact admission limits

| Reader or partial diagnostic | Stable outcome on seven original P05 archives |
| --- | --- |
| #440 `0e40fbef3e1e845f5fcda95065ddb6821c453699` linked provider | Refuses the ordinary manager suffix before the resolved owner. |
| #121 `9e622542ab662366a47eb45f7b4761c2e5682694` linked provider | Refuses schema 1 `sgPntPntHorDist`, object 201, token/body offsets 7812/7833. |
| #121 plus historic G2 wrappers | Refuses schema 1 `moSimpleSurfIdRep_c`, object 252, token/body offsets 13824/13849. |
| #121 plus G2 and verified trim wrappers | Complete linked graph. The selected owner and both typed endpoints resolve. |
| Existing #121 ordinary semantic reader over that graph | Refuses `f870=0` at the ordinary boss profile gate, which expects 1. Independent native API reports a non-thin boss. |
| Existing #121 narrow profile and axis checks | The profile has three G2 value drivers. Its axis line has `f20=1` while the ordinary open-axis line guard expects zero. |

The aggregate owner remains unresolved. Integration requires the manager
suffix and both schema dependencies, plus separately qualified handling of
the three actual dimension/solver owners and nondefault body-mode word.
Recognizing the fixed line must use its single actual matching unary
relation and positive owned mark. A wider accepted number alone would
also admit an unrelated reference. Further narrow qualification should
train on an independent fixed-axis/owner contrast and exercise P05 only
with the frozen rule. This checkpoint publishes no production reader
changes or geometry qualification.

For the discovery contrast, use a Top-plane rectangular meridian with
two distinct collinear construction segments in the same profile.
Separate their endpoint stations and persistent IDs. Use one as the
selected axis in each independently authored source while retaining the
other as a decoy. Start with a partial positive turn so swapping only
`ReverseDirection` gives a measurable opposite sweep. Capture actual
`IRevolveFeatureData2.Axis`, axis kind, selected profile, persistent
selection reference, ordered world endpoints, relation operands,
angular driver and rebuilt body from a fresh process. Vary the three
profile dimensions individually. Freeze the resulting rule before
repeating the P05 comparison. Record the native merge property with its
actual body count and kept state so the separate `f870` predicate can be
qualified on its own evidence.

## Replay

```powershell
python -B re/solidworks/records/VerifyP05RevolveAxisBoundary.py --reader <exact-121-checkout> --reader-kind 121 --fixtures <full-checkout> --fresh-native-root <private-native-root>
python -B re/solidworks/records/VerifyP05RevolveAxisBoundary.py --reader <exact-440-checkout> --reader-kind 440 --fixtures <full-checkout>
```

Each Windows result reproduced twice. With the optional frozen fresh
receipts, the #121 report SHA-256 is
`0f5899030281a92693fe2b869f3b200c050a8dbf084557b39cb5cd2796b1b467`.
The #440 report SHA-256 is
`6951fcb6c40b5fdeecf2dd5bfdab411477999bb1e61d5625fc3cbc17c579552c`.
All operations are offline.
