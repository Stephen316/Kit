# Working build receipts

Run the working-file launcher with the pinned cut_owner or blind_owner profile.
The cut route saves CutInput.json before enriching the output receipt. The
validation runner receives its digest, the document path and matching native
report descriptors. The blind route receives the frozen registry baseline and
can also accept pinned blind_source_evidence. Both routes require independent
owner verification of the source bytes and build before using a candidate.

At b68db85460 the two-file launcher matched both boss depths and the blind
and through-all cut observations. At f77568e321 the standalone validation
process bound both documents to the existing frozen pair and returned zero
attempts and no qualified targets. This verifies recovery only. Native qualification
remains outstanding.
