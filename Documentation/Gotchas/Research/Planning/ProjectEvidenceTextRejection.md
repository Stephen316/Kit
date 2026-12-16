# Project evidence updates can reject accumulated text

Appending a bounded result to an existing project evidence field can fail.
On 2026-12-16, a 1,521-character update returned `Column value must be a valid value for text column`.
The mutation did not update the field.
The error did not specify a length limit, so no exact limit is established here.

Preserve the existing evidence instead of truncating another owner's record.
Read the item's other evidence fields before selecting an appropriate unused field.
A concise update to `Decoder evidence` succeeded and was verified by readback.
The parent task retained `In Progress`.

This occurred while publishing the [switch counterexample replay](../../../Changes/Research/Supervisor/Catalogue/Scheduling/SwitchCounterexamples.md).
