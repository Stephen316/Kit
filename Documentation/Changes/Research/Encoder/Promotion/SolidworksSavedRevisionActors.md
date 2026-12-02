# SOLIDWORKS saved revision actors

`ReadModelSaveHistory` inspects the complete typed modern ModelHeader for
the observed one- or two-user roster. It retains each ordered feature log,
its creation and modification events, numeric user and company slots, and
the exact stamp spans. The source core-history command now checks that the
saved modifier belongs to the roster, and that the core creation and save
clocks match the typed self-reference, header and configuration index.

The frozen six native edit and restore saves from SOLIDWORKS 34.4.1.1011
have two users, one blank company row, and 26 feature logs. The original
stock and pre-native generated input each have one user. In all six
native saves, the independent XML core modifier matches roster slot 1.
That slot owns one new modification in each edited archive and two in
its restored sibling. The configuration save clock and session stamp
match the same header state. The evidence receipt omits user names.

`VerifySavedRevisionActors.py` takes the original off-repository audit,
its SHA-256, and an unused `--out` path. It reads the pinned six saves and
the phase receipts, reproduces every complete core XML through fresh
processes, and rejects both an out-of-range stamp slot and a core modifier
outside the saved roster. Keep the two original
header copies and lifecycle receipts in the private evidence bundle.

The existing single-user ModelHeader writer profile remains narrow.
General actor and company history construction, portable feature identity
through open/save, and ownership of the saved body partition still
require separate proof. These checks cover source observation and core
XML generation in research. A separate bounded constructor emits the
revision prefix from an explicit authored history request.
[Modeled revision roster](SolidworksModeledRevisionRoster.md)

[Typed read](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/ReadSavedRevisionActors.py) · [Verification](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/VerifySavedRevisionActors.py) · [Compact receipt](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/SavedRevisionActorsVerification.json) · [Roster gotcha](../../../../Gotchas/Conversion/Solidworks/Archive/Properties/RevisionUsersCanAccumulate.md)
