# SOLIDWORKS modeled revision roster

`WriteModelRevisionRoster.py` generates the observed modern ModelHeader
revision prefix from an ordered list of user names, explicit feature
histories and the model's target tree and session counters. Its JSON
request uses `kit.research.solidworks.modeled-revision-roster.v1`.
Pass `--intent`, `--intent-sha256`, and an unused `--out` path. Each
element of `features` has `tree_id`, `name`, and ordered `events`.
Each event provides `actor` and unsigned UTC `seconds`. The top-level
request also has ordered `actors`, `next_tree_id`, and `session_stamp`.

The generated prefix ends before the ModelHeader self-reference. It
binds each event to its current roster slot. The observed one- or
two-user profile has one blank company row and the original actor
owns creation. Complete archive publication still requires the
remaining header fields and independent native lifecycle evidence.

Fresh command runs matched the complete revision prefix of all six
saved native edit and restore files and two one-user controls. A
separately authored request with two new names, Unicode text and a
changed event time produced deterministic output. The typed archive
reader recovered the ordered actors and timestamps. Unknown modifiers,
a different creation actor and reversed event order refused.

[Writer](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/WriteModelRevisionRoster.py) · [Verification](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/VerifyModeledRevisionRoster.py) · [Receipt](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/ModeledRevisionRosterVerification.json)
