# Proposed control identity

Adding a planned blind control pair to the evidence digest changed the
reservation key even though all observations were identical. Hash observed
blind evidence before generating future proposals. Keep the validation
cases themselves in the reservation key and verify the full frozen payload
and earlier revision on restart.

See the [working replay](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/WorkingExtrusionReservations.md).
