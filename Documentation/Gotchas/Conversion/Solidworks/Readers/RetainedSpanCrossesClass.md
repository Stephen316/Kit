# SOLIDWORKS retained feature spans and physical record boundaries

A public `record_data` span preserves the reader's observed feature region. Its
start can follow the physical class prefix, and its end can include the next
class prefix. A changed SDK digest therefore gives a place to investigate. The
record's typed class and object boundaries determine which fields actually
changed and which owner writes them.

For the exact P03 Comments feature, the public retained span covers `[30,227)`.
The typed `moCommentsFolder_c` record covers `[6,203)`. The later 24 bytes belong
to the next class prefix. Follow the selected resolved stream with the typed
reader and confirm changing fields with single-owner generative controls.
Preserve the original digest and any differences that still lack an owner.

[P03 graph observations](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/P03GraphObservations.json)
