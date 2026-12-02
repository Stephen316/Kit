# SOLIDWORKS reduced intent and source graph comparison

A candidate can show missing links when compared with an editable request that
omits saved timeline rows, datum owners and corner entities. The same links can
be present in the candidate and the independent source SDK graph. The original
P03 comparison reported 65 differences against the reduced request and zero in
both direct source-to-candidate read modes. The direct reports still held
changed and uninterpreted native records.

Keep the original intent comparison and run the pinned source comparison in
both read modes. Record owners and unresolved native values even when the graph
references agree. Re-run all three comparisons when a reader starts exposing a
new saved dependency.

[Original comparison pins](../../../../re/solidworks/WriterResearch/P03CandidateIntent/P03GraphObservations.json)
