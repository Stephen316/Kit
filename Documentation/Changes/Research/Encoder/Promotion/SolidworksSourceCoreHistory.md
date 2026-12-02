# SOLIDWORKS source creation history

`WriteSourceCoreHistory.py project` reads a pinned modern P03 source archive
and records its typed core save properties. It checks both ModelHeader copies
and verifies the independently stored save actor, creation time and modification
time. It also checks the configuration index save time and session stamp.
Supply `--source`, `--source-sha256`, and an unused `--output` path.

The separate `generate` command constructs the core properties XML using the
retained source creation time and an explicit new save actor and UTC time.
Supply `--evidence`, `--evidence-sha256`, `--modified-by`, `--modified-utc`,
and an unused `--output` path. The earlier saved modifier remains part of the
source evidence. The command rejects a target save time earlier than the source
modification.

Pass the checked-in receipt path to the verifier with `--expected-report`.
Its fresh process runs reproduced the original core properties member byte for byte
with the same save values for all eight pinned P03 native saves. Two independent
generations with a new modifier containing XML metacharacters and a later
timestamp produced identical bytes. An independent XML read confirmed escaping
and the retained creation time. Older target time, incorrect source digest and
reuse of an output path were refused. The commands cover one XML member in
research. Coordinated ModelHeader and configuration updates and public writer
admission remain required for a source-preserving native save.
The typed reader also accepts the observed two-user native save profile.
[Saved revision actor evidence](SolidworksSavedRevisionActors.md)

[Research command](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/WriteSourceCoreHistory.py) · [Process verifier](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/VerifySourceCoreHistory.py) · [Verification receipt](../../../../../re/solidworks/WriterResearch/P03CandidateIntent/SourceCoreHistoryVerification.json) · [Save ordering](../../../../Gotchas/Conversion/Solidworks/Archive/Properties/SourceCreationNeedsSaveOrder.md)
