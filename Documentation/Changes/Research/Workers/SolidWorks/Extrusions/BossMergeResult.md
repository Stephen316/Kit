# Read the authored merge flag of a SOLIDWORKS boss

`BossMergeResult.Project(path, source_sha256, owner_id)` reports the
native Merge Result setting and its four-byte source span for a typed
boss in active Config-0. The value comes from the owner's end
specification. The strict input hash and native feature ID bind the read
to the working file. An unsupported layout or invalid flag returns a hold.

The covered controls include midplane, offset-start, thin, two-direction,
and up-to-plane bosses. The scoped rectangle reader supplies the
complete owner proof for offset starts. The report remains provisional
and does not establish which bodies were joined or rebuilt.

## Offline verification

At `0cb229535073d8c490425d74bfa375bd09802606`, 156 owner comparisons across
15 disjoint, exclusively training-owned cases matched the independent
SOLIDWORKS 34.4.1 reopen observations. The five cases omitted from rule
derivation provided 52 comparisons with both flag values. In three
normalized-stream probes, flipping the flag changed the read and a word
of 2 was refused. An isolated process using working reader `9a69314af9`
also read a previously unseen working part and reproduced the retained
offset-start and up-to-plane values.

See the [serializer rule and evidence roster](../../../../../../re/automation/InferenceGrid/Authoring/Independent/BossMergeResult.md).
