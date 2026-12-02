# Preserve saved SOLIDWORKS boss body and sketch ownership

For a verified standalone rectangular blind boss, the SOLIDWORKS reader uses
the saved body folder to obtain the body name and visibility. The folder must
match the active configuration and the body atom on the typed boss. The
portable body records the native atom and the source spans for both values.
Full reads and design-only reads apply the same ownership checks.
[Saved folder evidence](../../../../Gotchas/Conversion/Solidworks/Readers/BodyFoldersRequireResolvedAtomOwnership.md)

The constrained rectangle research constructor now uses the checked sketch
endpoint references when it emits driving dimensions and their display records.
The [native distance record](../../../../../re/solidworks/WriterResearch/RectangleDims.md)
describes the ordered operands. The exact candidate from
[PR #325](https://github.com/TryUniCAD/Kit/pull/325) retains its old digest with
this change. The constructor still uses the scoped rectangle grammar and the
public writer still requires qualifying source and native measurement evidence.

SDK and CLI checks recovered the saved `BlindBoss` name, visible state and
atom 101 from the tracked 12 mm P03 source. The tracked P04 cut retained its
existing body assignment. Before and after SDK reads compared 51 pairs, and
nine archive controls exercised invalid ownership and a renamed hidden body.
Offline generation matched fourteen pinned saved
dimension and presentation controls. Two independent Front and Right neutral
models also reproduced their original output hashes. No new native output was
measured in these checks.

Two strict intent replay processes on the combined update produced identical
reports. The report SHA-256 was
`c94a2d5d66e1b3eff818a789d00e35308c9fc802c5d15c54d4dbe62698817f4f`.
The full SDK still refused the candidate's missing readable Parasolid payload.
The design comparison still reported 65 reference differences and 189 issues.
