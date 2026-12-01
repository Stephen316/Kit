# Closed-profile links must resolve inside their sketch

## Expectation

Each identity in `Sketch.closed_profile_entity_ids` refers to an entity in the same sketch.

## Observed behavior

The earlier comparator resolved profile operands against all graph nodes.
A parameter or an entity from another sketch could satisfy that global lookup.
Both authored malformed controls returned `equal_observed_graph` against independent copies of their inputs.

## Workaround

Use the [ownership-aware comparator](../../../Changes/Research/Readers/Comparison/SemanticProfileMemberOwnership.md).
For `profile_member_outside_sketch`, use the reported member path and input hash to inspect the sealed document.
Check the selected profile against its source sketch's entity inventory before correcting the reader projection.
