# Nested mate placement needs its source

A pair of matrices in a root assembly does not establish whether the child matrix is relative to the parent occurrence or already expressed in the root. Multiplying them without a measured frame relationship can produce a plausible but unverified placement.

In the retained `ENSAMBLAJE DE MOTOR V8.SLDASM` (`c1057dd8cf88808c017376e6f04bd50418bd9797f2ffb1d811a5836289b17a10`), the pinned reader reports a mate occurrence route `[333, 371]` with two source XML matrices. The root occurrence has a nonidentity rotation and translation, but the nested `ENSAMBLAJE TURBO.SLDASM` source is absent from the supplied retained corpus. A strict read reports the missing nested mate source. The [paired component report](../../../Changes/Research/Readers/Assembly/PinnedComponentLinks.md) does not establish native parent-relative transform semantics.

Keep the nested root placement held until each component source and configuration is pinned and an independent native or equivalent measured frame comparison establishes the composition. Direct root occurrence XML mirrors may still be reported with their source-consistency limitation.
