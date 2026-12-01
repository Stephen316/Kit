# Measure a source-free two-sided Fusion lifecycle

Fusion 2706.1.17 opened and rebuilt the sealed model-derived cylinder.
Independent native controls matched its material name, density, appearance
name and RGBA. Eight distinct application processes covered both controls,
along and against driver edits, restores, saves and fresh reopens.

The strict SDK read all four native saves. The checked driver, inventory,
material, appearance and physical fields matched their respective probes.
Both restored graphs retained two differences from the original candidate.
Fusion allocated a different local material ID, and the body reference
changed with the corresponding material record. This result leaves exact
restored graph equality and public conversion qualification open.

[Native measurements, input and save hashes, and pinned SDK results](../../../../re/Fusion/LocalOracle/CircularSpanLifecycle/DirectOwnedNativeContrastLifecycle.json)
