# SOLIDWORKS P03 reduced intent reference audit

The P03 reference audit verifies the pinned original and current reports against
their independent source and candidate SDK JSON. Its compact result retains the
original reference rows and IDs, the multiplicity on each side, and the newly
published Origin-to-Front row. Full and design-only source and candidate graphs
have 57 matched nodes and identical bidirectional reference multisets. The
original pair has 151 edges and the current pair has 152. The reduced intent
of both revisions omits 31 native graph nodes.

The 65 original differences cover 48 default timeline, eight saved corner,
four other datum, three axis selection, one sketch support and one linked depth
row. The current native source and candidate each have an Origin datum edge
that the reduced intent leaves unrepresented. The audit preserves the 65
original rows and reports the new edge separately.

Pass `--checkout`, `--original`, `--current` and an unused `--output` path to the
verifier. The original and current arguments are the directories holding each
frozen manifest and its SDK and comparison reports. Two fresh runs produced
identical results, and reversing the input directories was refused. The audit
checks reference multiplicities. Whole-source equivalence still requires native
record, payload, and lifecycle evidence.

[Verification tool](../../../../../re/solidworks/WriterResearch/P03ReferenceRows/VerifyReferenceRows.py) · [Frozen row audit](../../../../../re/solidworks/WriterResearch/P03ReferenceRows/ReferenceRows.json)
