# Signed depth inference needs the direction owner

## Expectation

A stored distance scalar can appear to encode signed extrusion depth directly.

## Actual behavior

The retained P03 corpus stores positive distance magnitude for both extrusion directions.
The separately recorded direction owner changes on the negative-direction challenge.
The existing signed-depth scalar-only inference therefore refutes its candidate at that challenge.
Its empty held-out split also prevents promotion through the independent-evidence gate.

The 2026-12-07 failure-inference execution retained this completed assessment in `D:/KitRuns/ReaderWriterFailureInference20261207`.
The receipt is `6a59e065cc3a9e1e57deb719001a8457bccdec019c8b1a96ce5f74bed02feda9` at source `74570d6eec694bff862322d44a0fa62cd87a2171`.
All nine deterministic jobs completed. Codec generation correctly refused the refuted rule.
This execution performed no native or model operations.

## Workaround

Keep the negative-direction challenge and the refusal.
Derive the scalar and direction relationship from the typed owner evidence and test independent held-out samples.
Do not relabel an untested scalar pattern as a signed-depth rule.
See the [existing typed reverse-boss finding](../../../../re/solidworks/DecodedPromotion20261127/Evidence/HistoricalReader/SolidworksReverseColdBoss.md).
