# Equal sketch segment count

The research capture for `sk-segment` passes 2 as the division argument for the written three-segment case. It requires exactly three nonconstruction line segments of 10 mm before fixing them; the existing checker still verifies their positions and full reopened geometry. This is a candidate correction, not a native acceptance claim.

A retained `Registry/g2` capture in batch `02161194d5bc21fc`, case `51c1115be1795389`, used the prior argument 3 and measured four 7.5 mm lines rather than the specified three 10 mm lines. The adjustment is a hypothesis from that observation and requires a fresh native capture and reopened measurement. The installed API help describes the argument as a segment count, so its documented wording does not establish the proposed interpretation.

Offline evidence: the staged full authoring source set was compiled against the installed interop assemblies, and the original frozen case was checked without launching SOLIDWORKS. Native division and fresh measurements remain unverified.
