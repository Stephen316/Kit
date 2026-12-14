# Catalogue replay neutral bytes need a research envelope

## Expectation

A neutral JSON document from a replay can look suitable for conversion.

## Observed behavior

The catalogue decoder returns the canonical SDK wire for deterministic comparison.
All 570 retained replay inputs reproduced their prior neutral digest.
The inspected raw wire included `solidworks_source_bytes` and lacked `kit.research_read_status`.
A byte-identical replay does not establish portable semantics.

## Workaround

Read `document_json` inside the [replay evidence file](../../../../Changes/Research/Readers/Catalogue/CatalogueOfflineReplay.md).
The envelope preserves the exact wire and identifies it as unqualified research evidence.
Use the case report for the native comparison and unresolved findings.
Keep the envelope with the replay and its decoder identity.
