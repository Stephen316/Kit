# Catalogue failure cache and clustered replay

Catalogue decode workers now retain immutable research-only document-stage results and unresolved comparison receipts in the existing research controller store. Cache keys bind input bytes, the SDK source tree, runtime, strict decode options and specification/comparison revisions. Document decoding retains its two-read deterministic check. A comparison-only repair reuses the document stage; an SDK change invalidates that stage. Unsupported exceptions and nonrepeatable results are recorded but are not reusable decode successes. Oversized stage metadata bypasses caching.

Each unresolved reason creates a stable stage/error/native-code/feature-family/revision cluster. The ledger keeps every distinct job/input occurrence, the immutable input, unresolved receipt, aggregate cost and smallest observed input representative. Numeric incidental values are normalized in the signature; original reasons remain in the receipts. This representative is not a minimized reproducer. Cluster state does not establish CAD acceptance.

Use the existing controller and supervisor, with this research checkout as `--root`:

Automatic cache writes require the built-in layout with `Run/Store` and supervisor sessions under `Run/State/sessions`. Other existing decode configurations continue without caching and report the unavailable capability explicitly. Sealed replay refuses a missing authenticated cache store before decoding.

```text
kit research --root C:/Research/Kit controller --store C:/Research/Run/Store failure-status
kit research --root C:/Research/Kit controller --store C:/Research/Run/Store failure-replay --cluster CLUSTER_SHA256
kit research --root C:/Research/Kit supervisor --config C:/Research/Run/Supervisor.json run --idle-seconds 30
kit research --root C:/Research/Kit controller --store C:/Research/Run/Store failure-handled --cluster CLUSTER_SHA256
```

Replay groups occurrences by their retained native bundle and submits one `catalogue.decode` job per affected bundle through the existing controller. `--job JOB_ID` restricts the batch. An unchanged known failure is not resubmitted. Repeated requests for the same cluster/bundle/revision are deduplicated. Each replay has one controller attempt: deterministic or unknown reader failures never request another SOLIDWORKS capture.

Before replay, seal schema 2 requires all original canonical verifier/specification/control source pins to match the capture, then the unchanged canonical `VerifySolid` revalidates every fresh-owner, control, configuration and saved-file guard. A seal binds the capture result/receipt, authoring definition/fingerprint, report, bundle, canonical validator and complete retained case tree. The worker binds every staged artifact and dependency identity to that seal and checks canonical guards again before reading a cached document. Missing or changed evidence refuses reuse. SDK/comparison identities remain separate from this native-capture identity. Original capture paths must remain available; the command does not relocate or rewrite native evidence.

Partial neutral documents publish under `research.partial-neutral.*` in a research envelope containing the exact document JSON string, source/document hashes and unresolved qualification flags. This envelope is not a portable interchange document. They are research evidence, never production writer templates. `completed` remains the controller execution outcome; `decode_unresolved`, `portable_complete: false` and `native_acceptance: not_established` remain explicit. No repair model/provider is configured. Existing bounded desktop infrastructure retry remains unchanged. This first delivery does not classify every unknown native worker failure or add cross-run native capture import; those remain separate work.

The [schema-2 process proof](https://github.com/TryUniCAD/Kit/blob/1eab2f81096dabfb57b2cd505fc85ca08a9b7795/re/acceptance/CatalogueFailureCache20261205/SchemaProof.json) uses source `2f4deceff3ac30f5663328b165cd82207fa660ca` and eight retained CD7 archives.

The [schema-2 process proof](../../../../../../re/acceptance/CatalogueFailureCache20261205/SchemaProof.json) uses source `2f4deceff3ac30f5663328b165cd82207fa660ca` and eight retained CD7 archives.
All 25 captured native verifier, specification and control dependencies matched.
Every decode phase retained eight research envelopes and all 448 unresolved issues.
The original store and capture tree digests were unchanged.
No native runner was registered, and nondecode job counts were unchanged.

| Phase                 | Document cache | Comparison cache | Stage work, seconds | Controller process, seconds |
| --------------------- | -------------- | ---------------- | ------------------- | --------------------------- |
| Cold                  | 8 misses       | 8 misses         | 9.881               | 22.461                      |
| Warm                  | 8 hits         | 8 hits           | 3.329               | 16.023                      |
| SDK revision          | 8 misses       | 8 misses         | Recorded in receipt | 23.584                      |
| Comparison revision   | 8 hits         | 8 misses         | Recorded in receipt | 17.489                      |
| PR 476 SDK `8459afb9` | 8 misses       | 8 misses         | Recorded in receipt | 23.778                      |

Unchanged and repeated cluster requests deduplicated.
The actual PR 476 SDK replay covers these eight archives only and retains all 448 unresolved issues.
Custom ordinary layouts completed with cache capability explicitly unavailable.
Sealed custom layouts, old seals, changed specifications, changed capture identities and changed staged metadata refused reuse before publication.
Two current-source [process suite checks](https://github.com/TryUniCAD/Kit/blob/1eab2f81096dabfb57b2cd505fc85ca08a9b7795/re/acceptance/CatalogueFailureCache20261205/ProcessSuite.json) passed in 48.69 seconds.
The [archive preparation failure](https://github.com/TryUniCAD/Kit/blob/1eab2f81096dabfb57b2cd505fc85ca08a9b7795/re/acceptance/CatalogueFailureCache20261205/FailedArchiveAttempt.json) remains recorded with its unchanged-original evidence.
The [offline copy gotcha](../../../../../Gotchas/Research/Offline/GitArchiveResearchCopies.md) explains the safe preparation path.
The earlier schema-1 [stage proof](https://github.com/TryUniCAD/Kit/blob/1eab2f81096dabfb57b2cd505fc85ca08a9b7795/re/acceptance/CatalogueFailureCache20261205/StageProof.json) remains historical evidence.

Two current-source [process suite checks](../../../../../../re/acceptance/CatalogueFailureCache20261205/ProcessSuite.json) passed in 48.69 seconds.
The [archive preparation failure](../../../../../../re/acceptance/CatalogueFailureCache20261205/FailedArchiveAttempt.json) remains recorded with its unchanged-original evidence.
The [offline copy gotcha](../../../../../Gotchas/Research/Offline/GitArchiveResearchCopies.md) explains the safe preparation path.
The earlier schema-1 [stage proof](../../../../../../re/acceptance/CatalogueFailureCache20261205/StageProof.json) remains historical evidence.
These observations do not establish matched throughput or portable conversion acceptance.
Current-head CI and configured review remain required.
