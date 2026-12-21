# Projected sketch and cap measurements

For single-face block projections inspect `projection_operands` in each
feature-insert measurement. The collector requests selection access on
the projection definition and releases it after reading. It compares
the definition sketch with the named source sketch and checks the one
returned face against the requested cap and its opposite during rollback.
The face must belong to SeedFeature and match the selected normal.
Both direct and persistent comparisons must distinguish the two caps.
The selected persistent reference must resolve to the requested face.

[Private staging](ProjectionStaging.md) requires the reserved collector
source digest. Use a clean checkout preserving Git blob bytes. Recreate
the reservation after source changes. [Private scoring](ProjectionScoring.md)
requires operand evidence at build, fresh open, unchanged rebuild and both
archive reopens. A wholly legacy report can still replay the previous
parent checks for exposed training. A partial set of operands fails.
[Parent lists alone](../../Gotchas/Research/ProjectionFaceParents.md)
cannot supply missing measurements.

## Windows evidence

At `158d7842d8` the capture sources compiled against installed interop.
Managed doubles exercised the operand method with matching inputs, a
swapped cap and a swapped sketch. Substituting the configured sketch
names into the synthetic records allowed full read replay across nine
exposed cases. The checker refused 12 mutations per state over 45 states,
including both swaps. The original nine legacy reports passed training
and failed the required operand check. Replay of 18 exposed files with
reader `2db4199026dc3` preserved all prior candidate results.

The smoke did not exercise native rollback, sketch wrapper equality,
persistent references across sessions or an archive occurrence mapping.
Staging rejected the previous collector before job creation. The updated
fixture compiled four cases and left the only job disabled with zero
attempts. No native acceptance follows from the managed observations.
