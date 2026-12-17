# Retained operation projections in edit discovery

SW-AUTO-PIPELINE connects #742 to the existing draft reader from #649.
OperationFields.py and ReplayRetained.py are unchanged Git blobs from
ae51f1d915bc43a5d88a06e465a853c0a1c3ffd0. The discovery worker calls Inputs
on accepted saves with tied draft angle locations. It checks the feature owner,
unique record placement within the reported stream, exact scalar bytes and
absolute offset. Consistent D1 results across the entire group add
operation_field and reader_location to edit_contrasts. Both hypotheses remain
visible. Disagreement keeps the control request open.

At 69175e5f97 CheckEditReplay.py replayed the twelve exposed Run36 saves.
All three cases identified timeline row 26 and record offset 1073. The second
match at 1611 remains present. The controller process check passed and
ReadSolidPins verified 313 files. See re/automation/Acceptance/EditDifferentials/Projection.json.
The two readers share SDK code. Agreement does not provide independent
native validation or authorize qualification. No fresh native calls were made.
