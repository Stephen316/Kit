# Distinguish direct parents of nested projection planes

Use [projection reservations](ProjectionReservations.md) with two disjoint
pairs. In each pair change only `operation.setup[i].from` on the plane
supporting the selected sketch. Both candidate parents must be earlier
offset planes identical except for name. Keep a coincident unused plane
and reverse creation order in the second pair. Keep the same sketch
geometry within each pair.

Inspect `projection_review.fields.plane_parent` and the corresponding
candidate rule. The two saves on each side must contain typed nested
references for the authored ancestry, agree with the measured singleton
parent and preserve unrelated measured parent lists. At least one strict
input must miss the selected parent to credit an improvement. A direct
parent switch cannot earn sketch support or curve source credit.

The existing [nested plane observations](NestedPlaneInputs.md) vary the
sketch support or curve source. They do not measure this one-factor
switch. The revised scoring process reproduced four retained reviews
covering 34 saves. A synthetic switch exercised the new score and 30
negative cases held or rejected. These checks do not qualify a decoder,
authorize capture or establish independent native validation.
