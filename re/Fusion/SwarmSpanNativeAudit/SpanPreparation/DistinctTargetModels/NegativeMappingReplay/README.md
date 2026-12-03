# Blue and green mapping refusal replay

The [replay](Replay.py) uses the SDK at `71ef7ffd6421fbf92bde3f3e3064982df695c125`.
It verifies both native summary digests and checks the sealed SHA-256 of every
archive before and after the replay. The [report](Evidence.json) lists the
private evidence paths relative to their common root.

The four independently authored stock controls match their respective
generated save's active and legacy color. The two compatibility schemas and
all alias definition fields agree. The stock package has 13 assets rather than
five, and its sole selected legacy noncolor property difference is
`swatch="Swatch-Sphere2"` rather than the generated empty string. The production
pair comparison refuses each stock archive at its material-owner boundary.
The explicit typed comparison reports the swatch difference separately. The
positive comparisons use generated descendants with matching complete alias
records after the diffuse relationship is checked for each archive.

The texture comparisons start with typed graphs parsed from four full sealed
archives. They independently change the layered mapping's active layer from
0 to 2, exchange the two role references while retaining their layer keys, and
move just the ASM copy of the maximum X cache coordinate by one binary64 ULP.
The unmodified graphs pass the structural check. Each changed graph must
refuse at the specific active-layer, owner-graph, or layer-consistency check.
Only the in-memory typed graph is changed. These do not exercise binary
emission or establish a new geometry tolerance.

Run using the locked SDK dependencies and the private root containing the
`FusionRoleControlBlueV2Native` and `FusionRoleControlGreenV2Native` folders.

```text
python re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctTargetModels/NegativeMappingReplay/Replay.py --evidence-root <evidence-root> --sdk <pinned-checkout>
```
