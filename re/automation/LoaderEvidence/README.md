# Local loader evidence

This Windows-only research capability runs pinned REA 6.7.0 against an operator-bound local target through Ghidra 12.1.2.
It does not load vendor modules into Python, start SOLIDWORKS, call a model or change global configuration.

## Operator boundary

Keep the binding, receipt key, tool distributions, targets, snapshots, projects and raw results outside every Git checkout.
Use a private, task-owned local NTFS directory that model tools cannot write.
The operator must verify publisher release digests, installed module signing identity, file version and SHA-256 before binding.
`target_version` is the operator's metadata assertion. The target digest is independently checked on every query.
`Bind.py` hashes the complete REA package, its adjacent dependency directory, Java tree, Ghidra tree and Node executable.
Preserve the dependency directory name `node_modules`; the binding refuses any other parent name.
These digests detect drift relative to the operator's approved installation; they do not prove publisher authenticity.

Run the operator-only binding command once. Supply absolute local paths for all arguments:

```powershell
python re/automation/LoaderEvidence/Bind.py --target <external-dll> --target-sha256 <approved-sha256> --target-version <four-part-version> --node <node-exe> --rea <rea-package-directory> --ghidra <ghidra-directory> --java <jdk-directory> --store <existing-private-directory>
```

The command refuses an existing binding/key. Preserve those files when changing installations; create a new store for a new binding.
Retain the returned binding digest in the trusted host configuration.
Never let a model choose the binding path, digest, tool paths, receipt key or adapter source revision.
Pin this adapter's source files in the host's controller identity too.
Do not expose `Bind.py`, source editing or raw output readers to the model as part of this capability.

## Query contract

The trusted host runs this command with its pinned binding arguments:

```powershell
python re/automation/LoaderEvidence/Query.py --binding <private-binding-json> --binding-sha256 <approved-binding-sha256> --query read-object
```

Only `read-object`, `read-class`, `serialize` and `resolved-features` are accepted.
These select fixed literal searches. There are no caller-controlled shell commands, code, regular expressions, addresses or output paths.
The first three query the defined procedure-name inventory. The last queries Ghidra's defined strings.
Results contain addresses and counts, never symbol text, strings, decompilation, target paths or provider error messages.
An empty result does not prove absence from the binary.

Each query validates the target and complete tool identities before and after the provider process.
A Windows byte lock serializes queries per store. The lock file remains on disk; closing its handle releases ownership.
Each run uses a fresh directory, a limited environment and a fixed argument list with no shell.
The provider retains its native Windows target-admission and owned-process controls.
The query timeout is 900 seconds. The command refuses unsupported providers, versions, envelope shapes and target identities.
After interruption, preserve raw diagnostics. A changed snapshot without an accepted receipt refuses subsequent queries; use a new store after inspection.

`Latest.json` and each run's `Receipt.json` contain an HMAC-SHA256 signed `payload`.
Verify this signature with the operator-held `Receipt.key` over UTF-8 JSON with sorted keys, compact separators and ASCII escaping.
Also compare `binding_sha256`, `target_sha256`, query, tool versions and expected evidence ID before importing results.
The HMAC authenticates local host custody to someone who already trusts the key. It is not a vendor signature or a public attestation.
The payload binds the raw-result digest and snapshot digest. The raw artifacts remain local for an authorized human investigator.
Each query keeps its exact snapshot bytes in its own `Snapshot.local.json`; later queries update only the shared working snapshot.
The key cannot protect evidence from an actor who can rewrite the binding, adapter or trusted store.

## Investigator integration

PR #541 is a separate dependency. Add a typed host action whose only model-selected argument is the query enum.
Have the host pin this source, binding and private key, execute the command, verify the receipt and return only its sanitized payload.
Do not give the model paths to raw results, snapshots or the target. Preserve its existing cumulative model ledger and native owner.
This standalone capability neither changes that investigator nor restarts a stopped run.
The current query surface proves local static access, not enough authority to infer a missing depth field.
Following a field requires a separately reviewed bounded xref/procedure-analysis action and independent evidence checks.

## Persistence and limits

REA snapshots retain workflow/evidence state. The Windows provider reports that its imported Ghidra database is ephemeral.
Retain a separate operator-run `analyzeHeadless` project when a persistent analysis database is required.
Do not pass that project off as the REA provider's reused database.
The local capability proof retains both kinds of artifacts and their hashes.

`Smoke.py` is an operator-only acceptance driver for an existing successful local receipt.
It independently verifies HMAC and artifact digests, exercises real refusal processes, restores its owned tamper probes and runs a real follow-up query.
It retains probe files and emits a sanitized source-bound proof. It never uses a fake provider or launches a CAD application.

Research success establishes neither a confirmed field rule nor production CAD acceptance.
Runtime path confirmation, field semantics, corpus generalization, held-out tests and every CAD success criterion remain open.
See the [change entry](../../../Documentation/Changes/Research/Loader/LocalLoaderEvidence.md) for measured execution evidence.
