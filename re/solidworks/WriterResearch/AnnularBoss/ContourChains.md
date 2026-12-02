# Annular profile contour chains

`write_annular_contour_chains` generates the bounded version-19000
`moProfileData.FUN_4bb2d5c0` collection. The surrounding writer supplies the
allocated `moProfileFeature_c` and the actual annular sketch it owns. The
model supplies the inner and outer members in the observed D19 chain order.
The writer requires distinct arc objects sharing the actual centre, a positive
inner radius strictly below the outer radius, and the matching sketch/profile
ownership. Chain member IDs follow the same ordinary arc-order allocation
used by the [geometry writer](SketchGeometry.md). The secondary arrays use
the corresponding zero-based local arc slots.

The [pinned archive profile schema](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/tooling/sw2026/serial/defs/ResolvedProfile.py)
places `f2b0` and the `n2a8` chain collection inside `d5c0`. The
[pinned chain schema](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/tooling/sw2026/serial/defs/ResolvedSketch.py)
and [native lead trace](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/FeatureBody.md#2-mosketchchain_c--the-lead-run-is-closed)
establish the two arrays and following fields. This branch emits the same
ordinary empty label, optional handles, pair map and trim pointers as the
existing rectangle chain. The three trailing signed words match all three
checked ordinary circle sources and the bounded rectangle writer. Class and
object allocations are emitted from the shared archive map.

## Physical evidence

D19's parent `d5c0` range `[10525,10688)` is 163 bytes with SHA-256
`c5bf92f0dce9b6f2dbe282968d3e7433e59bd72c694c15f7dc8eb1f10a305f2e`.
The 8-byte count prefix is followed by two distinct objects.

| Chain | Resolved span | Object | Segment member | Arc slot |
| --- | --- | --- | --- | --- |
| Inner | `[10533,10620)` | 215 | 2 | 1 |
| Outer | `[10620,10688)` | 216 | 1 | 0 |

The separately pinned typed owner report locates both under profile object
183. The direct wire walk independently joins each member to the actual live
arc, confirms the shared centre and validates the distinct radii. Generation
from the independently recorded geometry matches the complete range. A
translated, resized annulus retains these chain bytes. In a separate map with
an existing class definition, generation allocates objects 420 and 421,
and the first chain uses a class reference in place of a new definition.

The one-circle ControlCircle group `[8616,8711)` and the disjoint D20 group
`[10722,10885)` reproduce exactly. D20 has the same 2,1 member order and
separate centres. Therefore the position of a chain alone cannot establish
nesting. This writer preserves the supported inner-first order and checks
nesting from the actual annular model. It does not derive arbitrary SOLIDWORKS
chain order from the radii, coordinates, or reverse insertion. Crossed member
and slot references, swapped physical rows, outer-first model requests,
foreign arc objects and detached or unallocated profile owners are refused.

## Reproduction

The three exact native inputs are in `DiscoveryCorpus.json` at its pinned
#121 revision. Generate the independent D19 reader's `TypedOwners.json`
using [the documented disclosure command](../../records/AnnularDesignCandidate.md#reproduce-the-private-disclosure)
and verify it
with SHA-256
`f3c0a51087ced0046c709ea6b37c720555c8ef554151fdfcce7faea86b91d1bd`
and the correlation ledger from the [radius values proof](RadialValues.md).

```powershell
python re/solidworks/WriterResearch/AnnularBoss/VerifyContourChains.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --disclosure $typedOwners --correlation $correlationLedger
```

Two fresh offline processes returned identical JSON, SHA-256
`d0bdc5f334dc30ba3a2bfd136036099bd50a47f00591ac0e682f6721ff58eda2`
including the final LF. The separate pinned `SolidworksReader.py` batch
decoded all three native inputs and retained 64, 61 and 66 unresolved
items for D19, ControlCircle and D20 respectively.

The contour collection ends before the profile's following `ca30` body
state. The [empty caches proof](EmptyContourCaches.md) covers the exact
surrounding D19 branch. Populated sketch region and profile trim loops,
chooser uses, full display
parent, configuration transfer, body streams, and native lifecycle remain
separate work. Capture the next released two-circle controls with ordered
profile members, independent local arc IDs, shared centre identity and
individual edit/restore saves. Keep the separately authored reversed-order
model reserved for verifying the ordering branch after its rule is frozen.
