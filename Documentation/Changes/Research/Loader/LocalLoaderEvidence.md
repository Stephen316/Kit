# Local authenticated loader evidence

## Behavior

The [loader adapter](../../../../re/automation/LoaderEvidence/README.md) provides fixed, local static searches through REA 6.7.0 and Ghidra 12.1.2.
The operator binds external tools and a licensed target before exposing the query enum to an investigator.
The adapter checks complete tool-tree and target hashes before and after each query.
It refuses stale bindings, snapshots and tool identities.
Results contain addresses, counts and evidence identifiers.
Raw strings, symbols, vendor listings, private paths and errors remain local.
An operator-held key signs each receipt with HMAC-SHA256.

## Usage and configuration

Follow the [operator binding and query procedure](../../../../re/automation/LoaderEvidence/README.md).
Keep the binding, key, targets, snapshots, projects and raw results outside Git checkouts.
Use private local NTFS storage that the model cannot write.
Pin the binding digest and adapter source in the trusted host.
Only the query enum is model-selected.
No shell, model transport, native application capture or global configuration mutation is provided.

## Actual verification

The existing official Ghidra archive matched publisher SHA-256 `b62e81a0390618466c019c60d8c2f796ced2509c4c1aea4a37644a77272cf99d`.
Its metadata reports Ghidra 12.1.2.
All 5225 archive file members matched the installed release bytes.
The existing Microsoft OpenJDK runtime reports 21.0.8, build `21.0.8+9-LTS`.
Node reports 24.14.0.
REA doctor reports the Windows x64 Ghidra provider available with process-local settings.
No additional tool installation or global registration was required.
A Java download was interrupted and retained when an existing suitable runtime was located.

Five installed loader candidates have local size, version, digest and valid Authenticode observations.
The selected archive module is `swccu.dll`, version `33.0.0.5050`, 250696 bytes.
Its SHA-256 is `e655cafcc779be6bbae72ca185424e4cc273407f36948f2efc1cddce26e1db4b`.
The repository's historical loader manifest records a different build. Its addresses were not reused.
The real REA `ReadObject` procedure query returned two addresses: `0x30b2a560` and `0x30b33440`.
Evidence is `ev_1595b070e2479f32f160a766e3f738795682454b12910d4c0648d60a6e4bb69e`.
A separate headless project reported successful analysis, save and import of this module.
Both the local REA snapshot and persistent Ghidra project remain retained.

The shared-suite [process test](../../../../tests/Research/Loader/LoaderEvidenceProcessTest.py) passed locally on CPython 3.14.6 with pytest 9.1.1.
It checks real CLI refusal for stale binding bytes, unsupported schemas, path traversal and unknown queries.
It requires no vendor software and uses the existing complete-suite discovery path.
The first guarded provider attempt refused a copied dependency layout error.
The corrected real adapter execution and its receipt are recorded in the [capability proof](../../../../re/automation/Acceptance/LocalLoaderEvidence/CapabilityProof.json).
Ten process scenarios passed, including independent HMAC verification, stale target/tool refusals, snapshot/receipt tampering and concurrent access.
A real follow-up `ReadClass` query passed after those refusals and preserved snapshot continuity.
The proof pins every adapter source file and the retained project identity.
Each accepted query also retains its exact snapshot bytes beside its raw result and signed receipt.
Later queries cannot overwrite those retained snapshots.

## Limits

This delivery supplies a standalone host capability.
PR #541 still requires a typed action, pinned source/binding identity, local receipt verification and sanitized payload import.
The original model ledger and native ownership remain unchanged.
Field semantics, runtime path confirmation, held-out grammar and CAD acceptance remain unmeasured.
No decoder patch or loader field rule is inferred from procedure-name matches.
The current query surface cannot return decompilation or follow arbitrary xrefs.
Those actions require a separately reviewed bounded contract.

Remote CI, configured approval, project synchronization and merge-group acceptance remain unavailable or pending.
The [snapshot gotcha](../../../Gotchas/Research/Loader/ReaSnapshotIsNotPersistentDatabase.md) explains the provider persistence limit.
The [dependency-layout gotcha](../../../Gotchas/Research/Loader/ReaDependencyDirectoryIdentity.md) records the refused first attempt.
The [snapshot-retention gotcha](../../../Gotchas/Research/Loader/PerQuerySnapshotRetention.md) records why per-query copies are required.
Technical source review does not establish rendered accessibility or complete language-standard conformance.
