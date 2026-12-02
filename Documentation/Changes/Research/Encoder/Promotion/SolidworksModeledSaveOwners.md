# SOLIDWORKS modeled save owners

`BuildModeledSaveOwners.py` generates both ModelHeader copies, the active
configuration index and the core properties XML from the same bounded
standalone save model. Supply `--intent`, `--intent-sha256`, and an unused
`--out-directory`. The top-level schema is
`kit.research.solidworks.modeled-save-owners.v1`. Its `header` is a
modeled part header request. Supply the actual modeled `modifier` and
the `configuration_geometry_stamp` separately. The modifier must
already belong to the modeled revision roster.

The headers and configuration index share the session stamp. The
headers, configuration index and core properties share the modified
time. The retained creation time belongs to the headers and core
properties. The receipt records the computed two-second envelope clock
and the four complete member hashes. The tool produces loose research
members and a receipt. It does not construct an SLDPRT archive.

The verifier reproduced all four native members in six measured saved
archives and two one-user controls. A second authored request changed
the save actor, title, later save and update times, and configuration
counters. Independent readback agreed across all four streams and the
envelope clock. A separate process produced identical output and an
unregistered actor was refused before creating any destination.

[Builder](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/BuildModeledSaveOwners.py) · [Verifier](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/VerifyModeledSaveOwners.py) · [Receipt](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/ModeledSaveOwnersVerification.json)
