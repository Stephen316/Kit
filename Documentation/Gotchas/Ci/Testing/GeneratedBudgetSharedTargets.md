# Generated budget pressure must account for shared targets

## Expectation

Removing redundant patches leaves enough space to calculate positive padding for the generated-coverage process fixture.

## Actual behavior

The fixture copies current planning inputs, which grow as task evidence accumulates.
[Candidate a13ba8d53b4918ad61c7514aa295f1e3cc072cf5](https://github.com/TryUniCAD/Kit/actions/runs/46775925697) failed before the pressure request because calculated padding was negative.
Reproduction on its source head measured minus 9,350 bytes of padding after patch removal.
Four target snapshots duplicated their immutable before snapshots.
Accounting for the existing lossless target-sharing representation left 219,090 bytes of positive padding.
The production collector already applies this representation before considering source omission.

## Workaround

Calculate pressure from a context with both redundant patches and identical target snapshots accounted for.
Keep different target snapshots explicit. Keep the 900,000-byte output limit and complete-source assertions.
Require the production process to preserve the padded body, use shared targets, omit no sources and retain two verified generated receipts.
The existing case also runs in PR CI so later fixture growth is detected before enrollment.
See [complete source inventory and sharing](../../../Changes/Review/ExpandedSourceInventory.md).
