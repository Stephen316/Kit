# Generate changed Fusion circular span distances for research

The research generator builds a changed distance candidate from a strict native Fusion source and a persisted neutral edit. It supports the measured identity XY, untapered single-circle envelope with one literal driving distance changed per candidate. The generator updates the reciprocal parameter binding, regenerates analytic topology and mass properties, and rebuilds the affected segment's offset tables. It serializes unaffected typed state from the same source document and omits the stale previews.

Use the [reproduction procedure](../../../../../../re/Fusion/SpanDistanceEdit/README.md) to create a new output directory with each generated archive, the independently requested neutral document and the expected native measurements. The [candidate receipt](../../../../../../re/Fusion/SpanDistanceEdit/Receipt.json) binds the sources, generator fingerprint and all outputs.

Two isolated offline runs produced the same receipt and all 11 candidate archives. Every candidate passed a full typed reread and strict SDK comparison to the requested document. Eight invalid requests refused. These results cover candidate generation for bounded source-backed edits. Fresh native edit, restore, rebuild, save and reopen checks, unrelated holdouts, and presentation preservation remain required. Public writer admission is unchanged.
