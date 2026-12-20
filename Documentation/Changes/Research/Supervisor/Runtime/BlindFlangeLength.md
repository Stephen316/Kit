# Blind edge flange length

The supervised sheet-metal capture path pairs each selected edge with its
authored sketch through `AddEdges`. A nonzero edge error rejects the definition.
The common builder requests the blind end condition for its 10 mm length.
Inspect the phase and `offset_type` in failure evidence, then check the
`edge_flange` observation after creation, rebuild and reopen. Each native
read must return the blind condition. The edge, fold and flat-pattern
comparators also require an integer 1. Historical reports lacking this field
cannot qualify this end condition.

The combined collector compiled against interop 34.4.1.1011. Offline preflight
reported zero errors and 148 warnings. Replaying 672 historical measurements
preserved all outcomes, including 388 passes. That regression check does not
verify the new profile. Confirm the edge, profile ownership, constraints, bend
geometry and edit behavior with fresh native evidence before claiming success.
Existing retry limits and capture controls still apply.
