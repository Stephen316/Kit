# Bounded local serializer owner tracing

This research host authenticates five current model-class roots, then exposes two fixed actions.
It does not run CAD, invoke a model, read retained controls, or change a decoder.
All field evidence remains **partial** until independent span, corpus or runtime corroboration.

## Operator preparation

Use the immutable model operator descriptor from the loader integration.
`model.revision` must be PR 542 head `445c6db570163d7211cd3ececd5dbc35f7c5063c`.
The host reuses that revision's independently authored `Identity.py`, verified against its Git blob.
The descriptor's exact binding pins the target, Node, REA 6.7.0, Ghidra 12.1.2, JDK and dependency tree.
No source or history from that PR is copied into this branch.

The supported target SHA-256 is `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`.
Its registered application version is 34.4.1.1011.
The older version-33 archive proof does not qualify this target.

Supply a previously imported exact-target Ghidra project, its independently checked directory digest, and its project name.
Keep projects and vendor inputs outside repository checkouts.
Choose a new private local store.

```text
python re/automation/OwnerTrace/Prepare.py --operator OPERATOR --operator-sha256 HASH --project PROJECT --project-sha256 HASH --project-name NAME --store NEW_STORE
python re/automation/OwnerTrace/Host.py --config NEW_STORE/Config.local.json --config-sha256 RETURNED_HASH --initialize
```

These are operator-only arguments, never model arguments.
`Prepare.py` verifies the original project before and after copying, verifies the copy, and preserves the original.
It creates a separate random receipt key and configuration.
Keep the key, configuration, target, tool paths, imports, provider output and project private.
Verify the host source manifest before launching it.
The host also verifies source, binding, target, tools and project before and after tool execution.

Initialization uses REA `inspect-pe-resources` for target-bound identity evidence.
It independently walks MSVC type descriptors, primary complete-object locators and their hierarchy descriptors.
It resolves each primary vtable's slot 5 and requires a unique executable `.pdata` procedure entry.
Roots are `moExtrusion_c`, `moEndSpec_c`, `moDisplayDistanceDim_c`, `moLengthParameter_c` and `moNodeName_c`.
An authored address is never admitted as a root.
The slot number is authenticated; its archive-dispatch semantics still require the current archive owner's corroboration.

## Model action contract

Send one JSON object on standard input to `Host.py`, with the operator-bound configuration arguments.
No other fields are accepted.

```json
{
  "op": "loader_follow",
  "handle": "RETURNED_HANDLE",
  "relation": "serializer_slot5"
}
```

```json
{
  "op": "loader_field_summary",
  "handle": "RETURNED_PROCEDURE_HANDLE",
  "facet": "member_access"
}
```

| Action                 | Selectors                                                                      | Result                                                                                                    |
| ---------------------- | ------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| `loader_follow`        | `containing_procedure`, `callers`, `callees`, `data_xrefs`, `serializer_slot5` | Authenticated bounded procedure handles and explicit unresolved edges                                     |
| `loader_field_summary` | `archive_reads`, `member_access`, `version_gates`, `fixups`                    | Imported archive primitive signatures, widths, direct owner-member accesses, numeric predicates or stores |

Class handles allow only `serializer_slot5`.
Procedure handles allow summaries and their permitted graph relations.
The model cannot supply an address, class name, path, binary name, query, expression, script or command.
The sealed registry binds every selectable handle to target, immutable root snapshot, provider/profile, evidence, address kind, hop and permitted relations.
Only authenticated returned edges create new procedure handles.
Imported endpoints without unwind boundaries remain unresolved and do not become handles.

Every response has a local HMAC, target hash, snapshot digest and evidence ID.
Direct Ghidra evidence IDs use `direct-<facts SHA-256>`.
PE root evidence uses `pe-<root snapshot SHA-256>`.
These are independently authored receipts, not native REA evidence IDs.
REA identity evidence keeps its native `ev_` identifier separately.

The host invokes a fixed Ghidra script in a verified project copy with `-readOnly -noanalysis`.
The script checks the imported executable SHA-256 and disassembles only the authenticated procedure range in memory.
It emits structured facts; it does not emit pseudocode or instruction listings.
Archive widths require an imported, demangled `su_CArchive` read signature.
Member offsets use bounded high-p-code expressions rooted in the recovered first parameter.
This parameter's actual runtime identity remains unmeasured.

`version_gates` returns numeric comparisons explicitly marked `numeric_comparison_only`.
It does not call a literal comparison a version gate.
`fixups` returns stores with unresolved guards, not confirmed repairs or null branches.
Indirect calls remain unresolved.
Callers and data references are incomplete in a partially analyzed project.
`data_xrefs` filters provider references by their actual data-reference type.
It also authenticates the curated primary slot-5 cells directly from the pinned PE.
Those returned class edges carry explicit PE provenance rather than a Ghidra-reference claim.

## Persistence and bounds

The signed ledger charges at most 24 admitted actions, including root initialization.
It admits at most 12 distinct procedure addresses and three graph hops.
Each response contains at most 64 rows and reports candidate count, truncation and unknowns.
Three admitted actions without rows stop further work.
Refused model inputs do not launch an analyzer.
Initialization persists its signed charge before launching REA. A failed initialization remains signed and refuses another initialization in the same store. Preserve that failed store and its charge; do not prepare a replacement to evade the combined attempt limit. Other provider failures also preserve their already charged action.

Requests deduplicate by target, root snapshot, operation, selector and handle.
Procedure dossiers are also reused across facets after digest verification.
Each query keeps immutable raw facts and local logs in its own directory.
The verified persistent project remains unchanged.
A Windows job bounds the host tree to eight processes and 3 GiB committed memory.
Java uses a 2 GiB heap and two processors; headless analysis uses two CPUs.
Queries have explicit process and decompilation timeouts.
Job closure terminates only this host's descendants.
No global environment or settings change is required.

Preserve all earlier stores and the parent investigator's 131 charged model calls.
This ledger is a separate static attempt; it does not reset or replace the parent journal.
Attach its receipts to the parent through a source-pinned operator adapter before exposing these actions to that investigator.
The parent must authenticate the receipt key and root snapshot locally, retain the action ledger, and enforce the combined attempt budget.
The existing four-query adapter remains unchanged.

## Verification and next edge

Run the real local process proof against an initialized private store:

```text
python re/automation/OwnerTrace/Smoke.py --config CONFIG --config-sha256 HASH --proof NEW_PROOF
```

The proof checks tampered state, stale configuration and handles, action/procedure/hop budgets, scope refusal and immutable deduplication.
It also queries the current extrusion, end specification, distance display and length parameter.
Public process refusal coverage uses the repository's existing pytest collection and merge-queue shards.
No separate CI execution path is added.

The exact unresolved join is the active end-specification display reference to the driving length-parameter instance in the failing archive.
Independent owner-chain replay across retained controls and a parent-owned archive-cursor/runtime trace remain necessary.
No units, depth meaning, decoder rule, production support or CAD acceptance follows from static execution authenticity.

The independent-review regression runs `ReviewSmoke.py CONFIG NEW_PROOF` against the retained final private configuration. It uses a rejecting Node protocol fixture and copied cached structured facts; it launches no analyzer, produces no new format finding, and verifies that the original attempt remains unchanged. Its source hashes are recorded separately from the earlier live proofs.

The CodeQL guard repair changes `OwnerTrace.java`. Existing source-bound configurations refuse the changed bytes; prepare a new configuration before another query. Earlier proof hashes remain historical and do not attest the repair.
