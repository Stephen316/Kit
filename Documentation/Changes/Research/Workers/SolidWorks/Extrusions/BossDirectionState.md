# Read the two-direction switch of a SOLIDWORKS boss

`BossDirectionState.Project(path, source_sha256, owner_id)` reads the
native BothDirections switch for one boss in a generation-19000 part.
Results include the reverse flag, whether the first direction is
symmetric about the sketch plane, and the second end condition when the
second direction is enabled. The switch is tied to the exact typed
`moEndSpec_c.f08` member and its four-byte source span.

The reader checks that a two-direction end owns distinct depth displays,
dimensions and parameters. A midplane end uses one authored direction
and end code 6. The read holds unsupported end combinations, missing
owners, conflicting display records and changed input hashes. Results
remain provisional and do not establish native build acceptance.

## Offline verification

At `4927fcf83dda26691242f1a26cbfe2191e624d64`, 180 owner comparisons across
18 disjoint, exclusively training-owned cases matched SOLIDWORKS 34.4.1
native reopen observations. Six cases excluded from derivation supplied
60 comparisons. Thirty owners had BothDirections enabled, 24 had
midplane ends, and 24 had reversed direction. Four contradictory or
out-of-domain normalized mutations were refused. An isolated process
using working reader `9a69314af9` reproduced both end modes, read a
separate working-file boss, and refused a cut owner.

The retained two-direction cases have unequal authored depths. Native
qualification still needs a two-direction control with equal depths.

See the [serializer and evidence roster](../../../../../../re/automation/InferenceGrid/Authoring/Independent/BossDirectionState.md).
