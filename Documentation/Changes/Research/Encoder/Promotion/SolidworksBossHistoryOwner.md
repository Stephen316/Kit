# Preserve the saved SOLIDWORKS boss history name

The source-bound research constructor can preserve the original part name in
its header revision log. The current model and configuration keep the generated
document title. The [request binder](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/PartHistoryName.py)
verifies source and request digests before attaching the saved history name.
The [model header record](../../../../../re/solidworks/WriterResearch/ModelHeader.md)
describes the exact generation and inspection procedure.

The pinned P03 source records `Part1` in its revision log and `Part11` in its
current configuration. Offline generation preserved `Part1` alongside the new
document title. Only the two clear header streams changed. Two independently
authored names produced the same separation. Wrong digests, a substituted
source and invalid names refused.

The original request still generates the previously measured archive SHA-256
`29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a`.
The source-preserving archive has SHA-256
`49113a3553571997f10ce0c2e20feb0479ead00ef29ca8904233a64305f81414`.
That archive requires a new native receipt. Public writer admission is unchanged.
