# Fusion returns zero coordinates as floating-point values

A Fusion bounds measurement returned `0.0` for the unextended side of a
flipped circular extrusion. The expected JSON stored `0`. A strict scalar
type check rejected the measurement before rebuild.

Compare physical coordinates using the declared numeric tolerance. Keep
the original types in the raw evidence. Continue to require literal booleans
for the solid-body observation and exact integers for topology counts.

[Rejected observation and script hashes](../../../../../re/Fusion/LocalOracle/CircularSpanLifecycle/OracleToolObservations.json)
