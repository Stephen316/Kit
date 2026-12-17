# Extrusion intent filename

A frozen intent filename is keyed by the proposed controls and evidence
scope. It can differ from the SHA-256 of the JSON bytes. The reservation
ledger uses the raw JSON hash and exact payload. Read `sha256` from the
intent receipt or hash the pinned file bytes before comparing with the
ledger. Using the filename stem fails to recover otherwise valid cases.

The four retained competing extrusion intents each had different
filename stems and raw hashes. See the [admission process verification](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/CompetingExtrusionAdmission.md).
