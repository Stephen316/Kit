# Anonymous mate placements

SW-AUTO-PIPELINE extends #699. Run supervised assembly dependency coverage
with paired part reads. In Dependencies.json, mate_placements records endpoint
offsets and occurrence candidates. placement_path_mates lists those backed by
paired components. Original entity paths and solver evidence are unchanged.

Each anonymous endpoint requires one repeated 108-byte record in its own
selection slot with a four-byte tag, twelve finite doubles and unit scale.
Reject ambiguity within 1e-8 of every coordinate. Require maximum absolute
difference at most 128 binary64 epsilons in native metres and rotation entries.
These conservative research bounds do not establish geometry identity.
Require direct path controls and no conflicting comparisons.
[Selection multiplicity](../../../../../Gotchas/Research/Offline/MateSelectionMultiplicity.md)
limits the two-endpoint reader.

[Replay](../../../../../../re/automation/Acceptance/AssemblyCoverage/MatePlacements.json)
matched 600 named endpoint pairs and seven historical pairs. Six V8 cam mates
had paired placements. Two solver errors remain held at orders 240 and 480.
Missing sources keep exit 3. No solver or native conversion acceptance.
