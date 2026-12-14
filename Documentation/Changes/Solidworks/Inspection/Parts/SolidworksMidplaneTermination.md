# SOLIDWORKS midplane extrusion termination

The public SLDPRT reader now maps the established native termination code 6
to `ExtrusionEndCondition.MID_PLANE` and sets `symmetric` to `true`.
Operation attributes report `mid_plane` for the same operation.
Previously, both representations retained `native:6`, and the typed feature
reported `symmetric: false`.

Use the existing `open_document` API or decoding command without additional options.
Blind termination remains unchanged. Unknown native termination codes retain
their `native:` representation.

The mapping reuses the existing native code vocabulary.
It introduces no CAD runtime or donor data into production.
It does not qualify remaining native-only records, source inventory, geometry,
or editable target conversion.
Research receipts retain `portable_complete: false` and unavailable native acceptance.

## Verification

The deterministic research replay compared sixteen archives from two independent
fresh-process captures with their source-bound native operation measurements.
All sixteen candidate results matched termination 6 and the measured depth.
The scope includes altered depths, inch display units, and XZ/YZ support planes.
The baseline retained `native:6` and false symmetry for all sixteen.

Four archived public-reader integration cases passed with the candidate source path.
The initial invocation used the existing editable installation and reproduced
the four baseline failures. The corrected invocation explicitly selected the
isolated candidate `src` directory.
Shared merge-queue acceptance and configured review remain pending.

The [evidence record](../../../../../re/solidworks/CatalogueEndModes/README.md)
contains source hashes, replay commands, and remaining qualification limits.
The [owning register](../../../../Reference/Research/AutomationSteps.md)
tracks `A04-MidplaneTermination`.

## Bounded completion record

The owning automation register records the satisfied bounded exit and exact approved implementation revision.
The completion audit preserves broader semantic, native conversion and queue acceptance requirements.
Final documentation-head CI and configured review precede project closure.

Integration with main `67b81dd9fd19eef4486f3d67e381efb38a5b3d75` retains
the newer offset and second-direction metadata. The feature definition and
operation attributes share the established termination vocabulary. The four
source-bound archive cases remain part of candidate acceptance; previous native
measurements do not establish native conversion acceptance.
