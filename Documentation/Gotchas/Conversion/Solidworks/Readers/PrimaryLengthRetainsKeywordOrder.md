# XML dimension order can override primary extrusion selection

Expected: the extrusion operation uses the primary length selected by the native reader, and native depth-copy provenance belongs to that same parameter.

Observed: all keyword distance dimensions already use `kind="length"`. Semantic tagging therefore does not distinguish the primary length. Consuming the first matching kind followed XML order and could select a start offset, wall thickness or second extrusion direction. One offset-start control placed D19=5 mm first in XML while D1=10 mm appeared earlier in the native stream.

Workaround: select the existing primary from the bound length dimensions at operation construction and consume its value and native offset together. Preserve all remaining dimensions. This does not turn the existing native-offset preference into a proven general ownership rule.

[The pinned research replay](../../../../../re/solidworks/DepthPrimary/Findings.md) records 24 repaired comparisons across 223 archives, with semantic qualification still unresolved.
