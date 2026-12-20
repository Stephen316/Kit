# Zero is not a blind flange end condition

The shared builder passed zero to `IEdgeFlangeFeatureData.OffsetType` for a
10 mm flange. In the 34.4.1.1011 interop, `swFlangeOffsetTypes_e` starts
at 1 for `swFlangeOffsetBlind`. The separately recorded `OffsetDimType`
selects the dimension origin and cannot confirm the end condition.

Use the named end condition and read it back from the definition. The
`Edges` property exposes a setter in this interop, but the installed help
directs edge list changes through `AddEdges` and `RemoveEdges`. Check the
edge and sketch pairing independently. The earlier null creation result does
not isolate either setting as its cause.
