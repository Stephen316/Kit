# Compare a reference curve face array with extrusion caps

Run [parent contrasts](ParentContrasts.md) on exposed controls. For a
resolved source sketch, inspect `cases[recipe].typed_traces[file].curve_face_probe`.
A held result contains either a diagnostic reason or the candidate array,
component, face and surface spans, producer identity and cap alternatives.
Offsets are half-open in the expanded Config-0 resolved stream.

The probe searches the remaining neutral feature span for a unique compact
schema 1 suObArray definition. It tests a one-element count and reuses the
component face reader against previously resolved classes and objects.
The producer's two saved chooser rosters must agree. The candidate must
match one cap by file object, feature id, time word and occurrence, and
its four edges must match in order. Scratch allocations stay beyond the
compact reference range. Only established producer indices are reported.
The shared cap comparison also serves the embedded circle probe.

The [unwalked prefix](../../Gotchas/Research/CurveArrayOwnership.md) and
tail remain explicit. No strict input is changed. No target relationship,
selection rule, score or native acceptance follows from this diagnostic.

## Offline evidence

At `34e7bb335f` with reader `2db4199026dc3`, two runs per exposed manifest
produced identical reports. All 18 saves matched occurrence 1 with edges
4, 1, 2, 3. Previous case data and review results were unchanged after
excluding the new diagnostic. Eleven altered records per save failed,
including a changed occurrence, reordered edges and a duplicate definition.
Changing both occurrence and perimeter consistently selected the opposite
cap on all 18 synthetic controls. The original embedded circle control
passed and seven faults remained held. No opposite-cap native save was read.
