# SOLIDWORKS summary save provenance

For the proven modern empty keyed property manager, full and design-only part
inspection preserves the saved `last_modified_by`, `created_utc`, and
`modified_utc` fields in `solidworks.summary_save_provenance`. The reader
requires the native core properties root, the measured three-field sequence,
single-line modifier text and valid canonical whole-second UTC timestamps.
It withholds this optional record when the XML falls outside that profile.

The literal text scopes and their existing publication guard remain in force.
`last_modified_by` records the saved modifier. The authored summary author is
owned by the separate `dc:creator` field. The reader does not use either
provenance clock as a driver, or overwrite the separate target save context.

Integration reads the exact native P03 and generated source-order archives in
both SDK modes. An invalid leap-day clock withholds the provenance
without changing the original diagnostics or B-rep. The existing typed
sidecar generator additionally tied the save actor and clocks to the independent
ModelHeader and reproduced the complete ordinary XML in eight native controls. The generated document-property corpus digest is
`76446501f05f8a0087064f6023170f518ca07dc7e795443c03da32427b03fb7f`.

[SDK integration](../../../../../tests/Convert/Solidworks/Properties/SummarySaveTests.py) · [Typed generator evidence](../../../../../re/solidworks/WriterResearch/VerifyPartSidecars.py)
[Source creation history research](../../../Research/Encoder/Promotion/SolidworksSourceCoreHistory.md)
