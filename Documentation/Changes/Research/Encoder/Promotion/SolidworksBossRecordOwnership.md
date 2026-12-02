# SOLIDWORKS P03 retained record ownership

Use the pinned Comments and datum probes to investigate the native records
whose SDK `record_data` hashes differ between the original P03 part and the
source-order candidate. Both probes keep the original physical observations.
They use independently authored single-field controls to identify which bytes
belong to each typed field. The reader and graph comparison keep their current
qualification rules.

The Comments probe attributes all seven changed bytes in this pair to the
update stamp and two file timestamp words. Its typed reader observed the
same field locations across six P01 and eight P03 archives. The principal
plane and Origin probe attributes 53 changed bytes to class and scalar owners.
The portable plane frames agree in the frozen pair. The Origin `ProfileState`
word changes from 102 to 103, and six values occur across the eight P03
controls. Its effect on the model remains unclassified. Other record and
native field differences also remain open.

Both probes reproduced their pinned structured outputs in fresh processes.
The datum probe refused substituted inputs and wrong digest pins. The Comments
probe compared its class boundary against the SDK's retained span. The
observations establish field boundaries for the documented cases. Broader
regeneration and semantic equivalence require independent evidence.

The full SDK reads of both parts still report optional part text unavailable.
Their `Contents/CusProps` bytes agree and the existing typed empty-scope walk
consumes the complete 138-byte manager. The ordinary version-19000 admission
currently requires the simple empty-manager variant. An offline probe that
bypassed just that check then reached the unsupported
`moGhostBodyObject_c.FUN_4bf05390` owner in the ordinary configuration walk.
The property guard stays in force. The candidate's save actor and timestamps
in `docProps/core.xml` differ from the source, while the document and
configuration custom-property XML streams agree. Source property and save
provenance preservation remain open.

[Comments probe and controls](../../../../../re/solidworks/WriterResearch/ResolvedFolders.md#p03-comments-folder-contrast) · [Datum probe and controls](../../../../../re/solidworks/records/P03DatumRecordOwnership.md) · [Retained feature span gotcha](../../../../Gotchas/Conversion/Solidworks/Readers/RetainedSpanCrossesClass.md)
