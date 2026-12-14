# Authenticated investigator loader queries

Task `A08-InvestigatorLoader` connects the persistent investigator to the separately delivered local loader capability.
The host runs an operator-pinned adapter and verifies its receipt before exposing a public result.

## Configuration

The private investigator profile accepts an optional `loader` object.
Its fields are `root`, `revision`, `binding`, and `binding_sha256`.
The root identifies the separate adapter checkout. The revision is its complete Git commit identifier.
The binding identifies the private operator-created file. Its digest covers the exact file bytes.
Keep the binding, receipt key, vendor target and analysis artifacts outside Git checkouts.

The model selects only `read-object`, `read-class`, `serialize`, or `resolved-features` through `loader_query`.
It cannot select paths, addresses, commands, executable code, credentials or output locations.
`loader_capability` distinguishes static inventory access from unavailable field tracing.

For an existing campaign, preserve its directory, native executor, evidence descriptors, objective, authorization and shared ledger.
Run the checked controller upgrade with `--upgrade-from` and `--admit-loader`.
The admission value is the investigator's canonical SHA-256 digest of the complete new `loader` object.
Only initial loader admission is permitted. Replacing an existing binding requires a separate reviewed migration.
The old manifest and status remain retained. Historical model charges and native capture ownership remain unchanged.
Invalid bindings are rejected before the campaign manifest or status changes.
Repair PRs target the exact published controller branch, including a separately delivered integration branch.
Catalogue-backed investigation requires the numerical research runtime before any model reservation.
Windows native work additionally requires the locked supervision dependencies.
Use the prepared project development environment, including its locked NumPy dependency group.
The host exposes measured runtime capabilities without interpreter paths.
Checked controller upgrades retain recent sanitized tool history from earlier decision scopes.
Historical qualification does not replace verification of the current proposal.
Stream inventory states total, discovery and withheld control counts explicitly.
Its withheld control is usable and intentionally hidden from discovery values; that omission must not cause another capture.

## Receipt boundary

The host exports exact adapter source bytes from the pinned Git object into its private executor directory.
The isolated interpreter ignores user site packages and Python environment overrides.
Unexpected executor files or changed exported source refuse execution.

The host verifies HMAC-SHA256 with the private operator-held key.
It checks the query, target, tool versions, evidence identifier and complete bounded payload shape.
It independently hashes the retained raw result and immutable query snapshot.
Only the sanitized payload enters model context. Keys, paths, raw listings and provider diagnostics remain local.

## Verification

Twelve local process scenarios passed against the adapter protocol fixture and real Git remotes during implementation.
They cover isolated execution, forged receipts, artifact tampering, invalid queries, stale pins and preserved evidence after follow-up.
Publication checks reject unpublished and changed remote controller branches while accepting the exact published integration branch.
The existing research suite passed seventeen CLI scenarios and twelve loader/Git protocol scenarios at `be866f686803eb19511ae4da044e1b4df9c49570`.
Its two pytest processes completed in 192.93 seconds.
This coverage uses the existing merge-queue planning and execution path.

A real model selected `loader_query` with `read-class` for the signed registered build 34.4.1.1011 archive module.
The host authenticated its receipt and retained artifacts before returning one match and explicit residual unknowns.
That verification stopped after two decisions. The shared pipeline ledger retained all 145 cumulative charges.
The [source-bound evidence](../../../../re/automation/Acceptance/InvestigatorLoader/Evidence.json) separates the earlier build-33 capability demonstration from current-target verification.

## Limits

The additive [retained owner boundary](RetainedOwnerEvidence.md) exposes the two bounded owner contracts without new analyzer execution.
Its source pins, quarantine policy and exhausted combined budget are separate from the original inventory capability.

The current adapter returns static inventory addresses and counts.
These observations establish neither field semantics nor a confirmed loader path.
Bounded cross-reference analysis, procedure analysis, runtime confirmation and independent corpus qualification remain separate work.
This feature establishes no decoder repair, native CAD acceptance or production conversion support.
