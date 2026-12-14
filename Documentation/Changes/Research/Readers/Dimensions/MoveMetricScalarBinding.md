# Exact move coordinates survive metric display rounding

The move-body decoder previously required the displayed metric number to agree numerically with the binary scalar.
A native edit from 12.5 to 13.125 mm saved the exact coordinate as 0.013125 m but displayed `13.13` with two decimal places.
The failed match discarded scalar provenance and left the move feature native-only.

The reader now checks the unique named scalar inside the matching move feature record against its saved metric display precision.
It preserves the exact binary value and eight-byte provenance span when the displayed decimal corroborates it.
Existing bound dimensions are unchanged.
Other feature families, unknown units or precision, duplicate identities, missing native identity, display-only scalars and inconsistent rounded values do not gain this binding.

## Verification

The supported offline catalogue replay processed all 16 original archives deterministically in 25.631 seconds.
Only the rounded edit's neutral document changed; the remaining 15 documents were byte-identical.
The recovered move has translation `[13.125, 0, 0]` mm and retains the displayed `13.13` text separately.
The exact D1 value has scalar provenance at offset 17400 in `Contents/Config-0-ResolvedFeatures`.
Original captures, receipts, source pins and the catalogue store were preserved; no native recapture occurred.

Unresolved entries changed from 930 to 928 by recovering one typed move definition.
All 16 archives remain `decode_unresolved`.
Structural/native-only records, retained payloads, the property diagnostic, the unnamed folder comparison and independent semantic/acceptance obligations remain open.
This change does not establish portable completeness or SDK output acceptance.

[Hash-verified grouped evidence](../../../../../re/automation/Acceptance/MoveBodyDecode/EvidenceGroups.json), [field finding](../../../../../re/solidworks/records/MoveMetricBinding2026.md), and [display-rounding gotcha](../../../../Gotchas/Conversion/Solidworks/Dimensions/MoveMetricDisplayRounding.md).

The complete native-reader process integration also passed 13 positive/refusal scenarios in 2.37 seconds, using independently authored stream records rather than private CAD fixtures.
