# Metric move display text can lose exact coordinates

Expect the saved binary translation to retain the authored coordinate independently of its displayed decimal precision.
The 13.125 mm move edit displays `13.13` in a two-decimal millimetre document.
Treating that display string as an exact scalar prevents binding the genuine 0.013125 m field.

The move-only reader now requires a matching feature owner, a unique named scalar, native identity and eligible role, known millimetre precision, and decimal-rounding agreement.
It exports the exact binary value while retaining source text and scalar provenance.
Ambiguous or contradictory evidence remains unresolved.
Do not increase global numeric tolerances or replace the binary coordinate with the displayed value.

See the [archived finding](../../../../../re/solidworks/records/MoveMetricBinding2026.md) and [change entry](../../../../Changes/Research/Readers/Dimensions/MoveMetricScalarBinding.md).
