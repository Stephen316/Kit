# Offset reversal needs the start-spec owner

The switch learner can retain many correlated feature-record bits even when the SDK already parses the authored field through a complete typed grammar.
The offset-start corpus leaves 95 bit candidates, while the existing rectangle Boss reader returns the start direction from `moFromEndSpec_c` after its variable-length offset display.
The end spec has different offset-reversal fields and a separate extrusion-direction field.

Use the full typed reader, require its Boss interval to match feature provenance, and read the complete signed i32 domain.
Do not use a class-marker displacement or assume that extrusion direction equals start reversal.
Keep unsupported start layouts outside the projection.
In the 580-file retained replay, one 1.1875 mm depth case fails the existing `rounded depth copy agrees with parameter` check before the start record. A valid-looking offset flag beyond that rejection does not establish a complete typed parse. Preserve the refusal and investigate that source; do not weaken the cache guard to enable a general rule.
See [the ownership finding](../../../../../re/solidworks/records/OffsetStartOwnership.md) and [the retained replay guide](../../../../../re/automation/Acceptance/OffsetOwnership/README.md).
