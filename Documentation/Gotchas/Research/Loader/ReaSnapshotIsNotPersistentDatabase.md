# REA snapshots do not retain the Windows Ghidra database

## Expectation

A snapshot option can appear to preserve the complete Ghidra analysis database between CLI commands.

## Actual behavior

REA 6.7.0 reports that its Windows Ghidra imported program and temporary project are ephemeral.
It deletes that database when the session closes.
The snapshot retains workflow and evidence state.
It does not establish that the next command reuses a saved Ghidra database.

The local archive-loader query produced evidence `ev_1595b070e2479f32f160a766e3f738795682454b12910d4c0648d60a6e4bb69e` with this limitation.
The [loader capability guide](../../../../re/automation/LoaderEvidence/README.md) records the observed tool versions and persistence boundary.

## Workaround

Preserve the REA snapshot for evidence continuity.
Keep a separate operator-run headless Ghidra project when analysis database persistence is required.
Record its target hash and tool versions.
Do not treat that separate project as proof that REA reused it.
Keep snapshots, projects and vendor-derived outputs outside Git checkouts.
