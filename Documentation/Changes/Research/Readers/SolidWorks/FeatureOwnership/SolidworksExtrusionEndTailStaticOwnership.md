# SOLIDWORKS extrusion end tail static ownership

The [exact-build research record](../../../../../../re/solidworks/records/ExtrusionEndTailStaticOwnership.md)
traces the five saved tail words of an extrusion's end specification.
Use it to distinguish source-preserved words from the inputs consumed by
the ordinary solid geometry path.

An independent original-image branch walk confirms the narrow ordinary
DelInitFace and KnitRes inactivity, and identifies cap comparisons that
remain reachable with the same selectors. The special-surface consumer
and source of noncanonical persisted values remain open. The SDK and
writer retention guards are unchanged.
