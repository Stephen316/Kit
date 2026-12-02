# Annular sketch radial presentation parents

`RadialPresentation.py` generates the existing ordinary Front sketch
`suObList` and both `moDisplayRadialDim_c` parents. The ordered label
inputs carry a specific actual G1 radius, local text XYZ and an
explicit selected leader. The two local U1 handles reference the
actual local sketch and radius slots. Visual ordering assigns the
separate display indices. Reversing visual order preserves actual
G1 identity instead of substituting visual index for radius slot.
Each parent generates its style, inline text, placement, radius and
reference-distance caches, unselected favorite, and radial return.
The writer uses no native input files or captured field values.

The [#121 radial rules](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/RadialStyleAndEngine2026.md)
and [spatial label proof](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/SdkSpatialRadialLabels2026.md)
establish the constructor, label/parameter split, local tangential
geometry and patterned style boundaries. The emitter combines the
common repository display codecs with the measured ordinary sketch
view and solved display route. The solver's status maps to color
4 in the [independently traced rectangle rule](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/RectangleDimensions2026.md).
Display mode 200 is the local annotation-view membership. Each saved
parent carries its visual index and one member of that view. No
alternate view selector is derived by default. Drafting settings
are inputs restricted to the proved layout. `ffd8` stays distinct
from both the prefix and selected-leader word.

The private length `f950` and one `f5b0` binary64 cache follow the
same actual driving value. `fad0` is the reference norm from the
actual centre on this local route. The normal coordinate of the
text is filed in `f6a0.f38` and does not change planar geometry.
`fa38` files the local leader direction independently of the
placement order. `ff80` is an explicit signed32 presentation value.
D21's fifth display has the independently observed value 7405669.
The value's applicability in an active leader branch is still open.
It supplies no selection default for further parts.

## Physical evidence

The pinned #121 reader completes and maps both streams for seven
disclosed parts. It follows every handle's `ff0/ff8`, that G1 node's
actual arc handle, its centre point and the exact local length.
The sixteen parents include radius, diameter and orthogonal frame
controls, normal offsets and an independently changed leader word.
All measured parent prefixes, active lengths, cache fields, style,
subtype tails and explicit raw selection domains compare physically.
The main emitter remains limited to two Front-plane radius parents.

| D19 resolved range | Result |
| --- | --- |
| `[7210,8800)` | outer radius parent, including actual handle `[7792,7932)` |
| `[8800,10319)` | inner radius parent, including actual handle `[9358,9473)` |
| `[7206,10319)` | complete generative U1 candidate. SHA-256 `d5cbeb627da1743154af0c11bb560a30ea2516548f38056b125a0080340b68a5`. Source SHA-256 `e19bcd484529935c72ebe221f9c58661be3ab6eb0bb8e360d08f69906db85621` |
| `[6049,10319)` | composed immutable points, arcs, two G1 values, fixed centre and U1 on one map through archive index 213. SHA-256 `3d98d4cd2aa49e2607e22222f1e61dace91e105c0ddd9daf850af9c98a5637b2` |

Thirteen disclosed parents agree exactly on placement. D19 inner,
D20 first and D21 sixth independently differ by up to four ULP in
the computed saved leader/vector, ratio and setback. For D19 the
actual differences are `[9505,9506)` (`f880.y`), `[9521,9522)`
(`f8a8`), `[9529,9530)` (`f8b0`) and `[9699,9700)` (`fa38.y`).
The two ignored foreshortening matrix words at `[8444,8448)` and
`[9963,9967)` use the established normalized zero rule. In each,
two source bytes differ. In total 3,105 of the 3,113 U1 bytes match.
The inner distance reconstructed from archived text disagrees by
one step with the distance implied by the saved offset even with
`hypot`. The composer leaves this as a source-precision question,
and does not recover the output by copying or fitting derived rows.

An independent synthetic model moves one label tangentially and
then changes only its normal offset. The first preserves both
length copies. The second changes only the normal text scalar.
A radius-only change with fixed label updates both length copies.
Reordered labels decode the actual G1 slot from the handle. Foreign
same-number driver/geometry and duplicate labels refuse. Failed
placement validation leaves the supplied archive and persistent
allocators untouched.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyRadialParents.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --radius $d01Archive --eight $d21Archive --reader $pinnedPr121Checkout
```

The verifier pins D17 and D18 through the terminal sequence controls
and reuses the other exact source and stream pins. Two fresh reports
produce JSON plus LF SHA-256
`c64845cc9b8894fa2aa2d60d36173ab0f50a814541f1f66e5bbca9b554223f21`.
The preceding fixed-centre verifier retains its earlier digest.

## Native discriminator and framing gaps

Obtain one exact baseline ordinary Front annulus with centre
`(5.371,-7.193)` mm, radii `23.719` and `11.137` mm, and both
dimension positions explicitly filed. Save, rebuild without changes,
save and fresh reopen in the existing capture workflow. In three
separate copies change only the inner label's local XY by
`(+7.4375,-3.21875)` mm, only its normal offset to `-0.625` mm, or
only the inner radius to `13.40625` mm. Capture API text/attachment
coordinates before and after placement, rebuild and fresh reopen,
the actual profile-frame and centre, and the typed `f880`, `f8a8`,
`f8b0`, `fa38`, `f950`, `fad0`, `f5b0` and `ff80` fields. The
three independent changes distinguish local/archived presentation,
radius and recall without deriving offsets from this same baseline.
Keep any alternate visual view or active leader selection separate.

The original radial composition begins at the point count. The
[profile framing follow-up](ProfileFraming.md) generates the profile
definition, sketch tag, post-U1 managers and support envelope and
composes the cold stream through EOF. Exact saved radial arithmetic
remains open.
The historic Boss `f128` merge request stays independent and untouched.
No native CAD, REA or held-out files were used here.
