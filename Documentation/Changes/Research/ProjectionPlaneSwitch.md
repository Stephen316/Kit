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

## Expanded stream challenge

At 0013215b5b, the exposed nested sketch-support pair provided four
saves. In each, HoldoutDatum and CoincidentDatum were authored from
RootDatum with the same 3.5 mm offset. Both precede BranchZulu and
BranchAlpha. Both branches originally referenced HoldoutDatum.

For each branch separately, locate the unique signed 32-bit parent ID
inside its typed reference span and substitute the coincident alternative
in a private copy of the expanded resolved-feature stream. Leave the
archive and measured observations intact. Replay the typed archive and
working relationship graph. This is a fault injection procedure, not
a method for locating fields on new inputs.

Across eight substitutions, only the intended branch edge changed.
Sketch supports, selected curve source, wire geometry and face probes
remained identical. Inserting that row into the retained trace with
a deliberately false assertion of native agreement held the affected
case in all eight reviews. The other cases remained matched. Another
36 substitutions tested self, absent, negative, sketch and forward
references. All held plane ancestry while retaining the source and
support evidence. A second run reproduced the same graph results.

The reference word moved by 522 bytes between repeat saves. No absolute
offset enters the reader. These observations distinguish the selected
ID from creation order in the diagnostic path. They do not prove that
SOLIDWORKS would accept a changed reference or establish a native switch.
