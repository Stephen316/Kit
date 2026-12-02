# SOLIDWORKS modeled standalone part header

`WriteModeledPartHeader.py` generates the whole modern standalone
ModelHeader from a typed revision roster, target file identity, save
clocks, world bounds and observed standalone profile fields. Supply
`--intent`, `--intent-sha256`, and an unused `--out` path. The
`kit.research.solidworks.modeled-part-header.v1` input embeds the
modeled revision request and adds `file` with `path`, `title`, and
`configuration`. It also carries `created`, `modified`, `updated`,
`body_stamp`, `license_flag`, `license_type`, `visible_sketches`,
and `bounds_m` as lower and upper world points in metres.

The constructor reuses the established standalone self-reference and
tail emitters and calculates the radius from ordered binary64 sums.
It produces one complete header member using a single archive
allocator. It does not construct an archive or attest application
acceptance.

Fresh writer processes reproduced the full header of 14 pinned P01/P03
controls and six native lifecycle saves. Four controls distinguish the
native ordered radius expression from the earlier mathematical norm
at binary64 precision. Separately authored file identity, bounds,
visibility and save clocks survived a typed full-header decode, with
identical repeated output. Reversed bounds and an update after save
were refused.

[Writer](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/WriteModeledPartHeader.py) · [Verification](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/VerifyModeledPartHeader.py) · [Receipt](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/ModeledPartHeaderVerification.json) · [Radius precision](../../../../Gotchas/Conversion/Solidworks/Archive/Geometry/HeaderRadiusDependsOnEvaluationOrder.md)
