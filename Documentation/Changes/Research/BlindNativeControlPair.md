# Prepare native-name blind extrusion controls

`BlindControlPair.SelectPair` accepts a retained P03 discovery row, a working
owner shape, exposure tokens, normalized prior claims and the planner checkout
revision. For a `D1`-only shape it prepares two P03 cases with native depth naming,
checks baseline, edit and variant identities against supplied evidence and claims,
and replays each case through the local authoring planner. The planner checkout
must be at the supplied revision. The return is preparation only and does not
authorize or start capture. The caller must supply all relevant prior planned and
claimed cases and enforce capture ownership before any later native execution.

An offline smoke check against the retained exposure store prepared two disjoint
pairs through the planner, including a second pair after the first was supplied
as prior claims. A non-D1 shape was rejected. No native capture was performed.
