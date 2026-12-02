# SOLIDWORKS populated ghost configuration reads

The ordinary version-19000 configuration decoder reads inline ghost body
objects in `Contents/Config-0`. It retains the identifier, reference kind,
flags, primary and counted source identifiers, optional tagged geometry and
counted point payload. The archive map and complete physical stream still
have to validate. Unknown concrete geometry classes refuse through the
existing configuration registry.

The exact P03 native source and generated source-order part now consume
both configuration sections to EOF. Each contains one type-20 ghost row with
ID `10001`, an unset source ID and empty inline geometry. Their 32-byte rows
have the same digest at different physical offsets. The source and candidate
finish at map counters 111 and 109 respectively. Independently authored
controls exercise zero and multiple rows within the counted source/point
fields, explicit present-null geometry, truncation and unknown ownership.

The scoped inline writer can reproduce the observed record, and complete
configuration publication still refuses populated ghost managers. Public
literal property admission and target-native qualification retain their
separate evidence requirements.

[Existing archive and loader evidence](../../../../../re/solidworks/WriterResearch/ConfigGhostRelation.md) · [Physical configuration integration](../../../../../tests/Convert/Solidworks/Configuration/Complete/GhostConfigTests.py)

[Populated configuration writer gotcha](../../../../Gotchas/Conversion/Solidworks/Archive/PopulatedGhostWriteGuard.md)
