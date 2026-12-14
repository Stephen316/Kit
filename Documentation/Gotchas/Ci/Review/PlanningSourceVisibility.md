# Planning metadata can exceed reviewer source visibility

## Expectation

A small planning update should retain complete source visibility in reviewer
compatibility checks.

## Actual behavior

The reviewer reads at most 160,000 bytes for an ordinary source file.
The generated-budget compatibility case serializes `Links.json` with Python JSON
indentation before adding its controlled change.
That representation can exceed the checked-in Prettier representation.

During PR #469, the checked-in file had 159,284 bytes.
Its Python-indented representation had 160,539 bytes before the controlled change.
The reviewer correctly omitted the input and refused complete generated coverage.
The process compatibility check failed at `input_complete`.

## Workaround

Keep the full scope contract in the owning register.
Use concise cross-links and avoid duplicated verification prose in `Links.json`.
Check both the maintained representation and the process case's serialization.
Retain the source-size limit, incomplete-input rejection, and generated coverage checks.

The [midplane change entry](../../../Changes/Solidworks/Inspection/Parts/SolidworksMidplaneTermination.md)
records the affected bounded delivery.
