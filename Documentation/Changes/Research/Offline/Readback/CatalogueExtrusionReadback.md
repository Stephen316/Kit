# Catalogue extrusion readback

[Compare retained SOLIDWORKS reopens](../../../../Tasks/ResearchCommandLine.md#compare-retained-solidworks-reopens)
accepts fresh-process checkpoints for the midplane, offset-start and
two-direction extrusion recipes. The verifier binds the native observation
to the configured case, original control, controller receipt and exact saved
archives before it opens any document through the SDK.

The comparison covers the feature tree, active configuration, body count
and profile owner. It compares the sketch frame and signed world direction
with the reopened sketch transform and extrusion reverse flag. It compares
the operation, primary and secondary depths, end conditions, symmetric mode
and signed start offset with native operation measurements. The start offset
sign comes from the [native offset-reverse flag](../../../../Gotchas/Research/Offline/Readback/ExtrusionOffsetReverse.md).

This comparison covers principal-plane profiles in these bounded recipes.
It leaves other extrusion types, body geometry and full native acceptance
to their separate verification procedures. Remaining reader evidence stays
in the report.

## Verification

Verifier `f03344558b0c91691393f0edb0bd8513d51175ce` compared the combined
reader `d58f4b5e9d827b35ce3d7efa615a78d64e1f2915` with 14 accepted Run34
cases. All 2,378 field comparisons matched across 126 archives. The run
included 56 midplane, 40 two-direction and 30 offset-start archives.
Four rejected checkpoints were outside the accepted input set. A run
that included a rejected checkpoint refused the batch.

The report SHA-256 is
`355673098fa3e1a14e464ad45a8da1bacf8ad56126fb1ebf7954e22eedfdf92e`.
