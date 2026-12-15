# Read-only serializer queries need explicit launch and import bindings

An existing Ghidra project does not make every imported call target a defined function.
The current model query initially returned member accesses but no archive primitive classifications.
The calls addressed PE import-table cells rather than function entries.
Resolve those cells through the exact target's import directory before demangling the archive signatures.
Keep unresolved imports and indirect calls explicit.

Direct Java launch also requires `ghidra.GhidraClassLoader` as the system class loader.
Without it, the launcher exits before executing the independently authored script.
The [owner-trace host](../../../../../../re/automation/OwnerTrace/README.md) supplies that property and verifies read-only project identity.
Its [acceptance record](../../../../../../re/automation/OwnerTrace/Acceptance.json) binds the corrected source to process evidence.

REA may create an ephemeral database even when it preserves a workflow snapshot.
Do not represent that snapshot as a reused persistent database.
The host uses REA for PE identity and a verified persistent project copy for focused direct queries.
The two provenance lanes remain distinct.
