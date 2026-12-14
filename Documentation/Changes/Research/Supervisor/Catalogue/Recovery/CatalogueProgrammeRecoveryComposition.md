# Programme recovery integration

The integration combines frozen programme source `bdc44435` with bounded cache, retry, build-diagnostic and concurrent telemetry repairs.
The source deliveries are PR 482 at `1eab2f810`, PR 488 at `06e2e13a9`, PR 489 at `de274d991`, and PR 490 at `8daf3402b`.
The proven runtime candidate is `45c43f58d94de87dc92ef86db62d736c2fa379d5`.
Its frozen checkout remains unchanged while this separate branch publishes evidence and test coverage.

The SDK and CLI trees are identical to the programme base.
Checkpoint-aware phases, the native-evidence binding helper, and existing build diagnostics remain intact.
No vendor software is included.

Use a fresh candidate-pinned native plan and an unused programme directory.
The CLI accepts `kit run --root CANDIDATE solidworks ...`.
Do not resume an older native plan with changed source or rewrite its source pins.
Keep original captures, failed attempts, checkpoints and receipts unchanged.

Checkpoint-aware reports add a `desktop_checkpoint` reference after canonical verification.
The integration independently validates its typed record, producer pins, execution/source/host binding and complete group evidence.
The immutable store retains the exact raw checkpoint and a separate provenance receipt.
Replay rechecks both artifacts, controls and canonical case outcomes.
It preserves the original annotation and independently compares the unchanged canonical verifier report.
Missing, corrupt or mismatched evidence refuses reuse.
This research replay requires the original host descriptor and native binary hash evidence, without launching or loading CAD.
See the [checkpoint provenance gotcha](../../../../../Gotchas/Research/Replay/CheckpointReportProvenance.md).

| Declared replay boundary                    | Files | Retained unresolved issues | Result                                   |
| ------------------------------------------- | ----: | -------------------------: | ---------------------------------------- |
| Newly sealed current-programme bundle       |     7 |                        459 | Cold/warm and source invalidation passed |
| Recovered checkpoint bundle                 |    11 |                        649 | Cold/warm compatibility passed           |
| Legacy bundle without checkpoint annotation |     8 |                        448 | Cold/warm compatibility passed           |

All original store/capture hashes and nondecode job counts were unchanged.
Checkpoint missing-artifact, corrupt-artifact, binding-mismatch and producer-pin refusals passed before publication.
Existing seal, specification, capture-identity and staged-identity refusals remain enforced.
[Source-bound summary](../../../../../../re/acceptance/ProgrammeRecovery20261205/Summary.json) and separate [current](../../../../../../re/acceptance/ProgrammeRecovery20261205/current.json), [recovered](../../../../../../re/acceptance/ProgrammeRecovery20261205/reused.json) and [legacy](../../../../../../re/acceptance/ProgrammeRecovery20261205/legacy.json) receipts retain the bounded evidence.

The real telemetry process proof preserved 640 records from eight writers and checked both-error and truncated-tail refusal.
The corrected compiler boundary passed after an inside-source fixture output was correctly refused.
The SDK cache process checks and owned retry proof passed without CAD.
Independent adoption checks verified 642 research, 4766 public and 247 native source files, plus explicit-root CLI routing.
These checks do not qualify fresh native operation or conversion.
All declared documents remain unresolved and `portable_complete: false`.
No automatic repair model provider is configured.

## Shared-suite process coverage

`tests/Research/Inference/Scope/CatalogueCheckpointReplayTests.py` joins the existing complete-suite discovery, planner and shards.
It runs the full controller protocol with private source/store copies.
Set the test-only `KIT_CATALOGUE_CHECKPOINT_STORE` fixture to an existing trusted checkpoint-aware Windows programme store.
Its original checkpoint, host, controls and binary hash evidence must remain available.
The test refuses missing or altered evidence and never registers a native runner.
Without that corpus fixture, the test reports an explicit capability skip.
Hosted CI does not contain this machine-bound native corpus by default.
Current-head CI and configured approval remain required, and merge-group acceptance remains separate.

The enrolled corpus process test passed on the preserved programme store in 132.34 seconds.
Published replay scripts retain the executed script hashes and separately record LF-normalized publication hashes.

## Review repairs

The telemetry emitter now closes a successfully opened owned document before propagating a serialization or append failure.
Cleanup validates the document identity and preserves both telemetry and cleanup errors if closing also fails.
An existing native-open failure retains its original cleanup path.
The real-process telemetry probe covers cleanup invocation, both-error preservation and refusal of partial trailing records without launching CAD.
The corpus test accepts only the explicitly enrolled retained programme store, rather than an arbitrary environment-provided filesystem path.
Inherited Windows process fixture typing and diagnostic SPDX/name repairs match the already accepted failure-cache component.
Planning verification evidence is moved losslessly to a tracked sidecar; strict planning limits remain unchanged.

The expanded telemetry process proof passed in 21.3203 seconds on committed repair `85d42c12d14238cc84fb94bf72f5ebf8df45a6e1`.
It invokes the compiled production emitter with an owned cleanup callback; it does not exercise a native COM document.
All eight writers and 640 records, success-failure cleanup, primary-failure no-repeat cleanup and both-error retention passed.
See the [revision-bound cleanup receipt](../../../../../../re/acceptance/ProgrammeRecovery20261205/TelemetryCleanupProof.json).
