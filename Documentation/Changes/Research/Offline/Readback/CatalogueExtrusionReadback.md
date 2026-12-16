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
sign comes from the native offset-reverse flag. The primary direction has a
separate reverse flag, so reversing the extrusion need not reverse its offset.

This comparison covers principal-plane profiles in these bounded recipes.
It leaves other extrusion types, body geometry and full native acceptance
to their separate verification procedures. Remaining reader evidence stays
in the report.

## Verification

The local smoke used three independently captured Run34 checkpoints with
the combined reader at `d58f4b5e9d827b35ce3d7efa615a78d64e1f2915`. All 28
archives matched the scoped measurements, including XZ and YZ profiles,
reversed extrusions, secondary depth edits and signed offset edits.
