# Sanitized review execution diagnostics

The review runtime now requests the pinned Codex CLI JSON event stream.
It writes `ReviewOutput/Diagnostics.json` and uploads that file with the existing one-day coverage artifact, including failed executions.

The artifact contains fixed event counters, turn usage, completed MCP call counts, process outcome, report-file availability and recorded source-delivery counts.
The source summary checks the immutable manifest digest and ledger ranges. It does not establish semantic review or approval.
A successful process with a completed turn and an incomplete report can now be distinguished from an emitted failed turn or process timeout.
The event contract does not expose every service termination reason. These counters cannot prove why the model stopped.

Unknown event names, source contents, messages, arguments, tool results, identifiers, credentials and stderr are excluded.
Event lines above one MiB are discarded. The reader retains only a bounded line buffer and fixed aggregate counters.
Raw stdout is drained through a pipe and never written to an artifact.
The configured model, reasoning, service tier, execution limit, report validation and approval gates remain unchanged.
The continuation loop from main remains intact: exact-session resume, one shared deadline, at most two attempts and no-progress termination.
Counters aggregate across attempts and the diagnostic artifact is finalized once on success or failure.
Only bounded canonical session metadata reaches the existing identity validator; raw stdout is never retained.
Malformed or oversized event streams fail session validation.

The contract follows the [official CLI 0.171.0 event definitions](https://github.com/openai/codex/blob/rust-v0.171.0/codex-rs/exec/src/exec_events.rs).
Process integration uses an executable transport fixture with success, failure and timeout streams, including credential-bearing payloads.
This verifies host capture and filtering, not a live model execution. The local Docker daemon is unavailable.
Local verification after continuation integration: 16 process integration cases passed, including the existing immutable bundle and report validation processes.
The diagnostic cases also exercise oversized and invalid credential-bearing lines.
Remote current-head CI, configured review and native queue acceptance remain pending.

## Continuation integration verification

Combined host-process coverage includes resumed progress, no progress, mismatched session rejection, failure, timeout and malicious payload filtering.
The pinned Codex 0.171.0 fake-service fixture verifies real client continuation with the immutable collector, reader and coverage validator.
The shared Linux container fixture also asserts diagnostic aggregation; local native Docker execution remains unavailable.
Local checks and exact tested revision are recorded in the delivery PR. No live account execution is claimed.

## Queue security findings

Queue candidate `3452adfc22e85eb67ca679d5fc19fcb412e3b748` reported
five Python CodeQL findings in the synthetic transport fixture. The fixture
now selects only the two fixed report destinations instead of constructing
a path from CLI text. Its non-sensitive event marker is named explicitly;
no real credential is used. Raw-marker filtering assertions remain intact.
Eight diagnostic and immutable-bundle process cases passed in 11.36 seconds.
Three invalid report destinations were refused without output files.
Fresh CodeQL and complete queue acceptance remain required.

## Deterministic container authentication

The diagnostics candidate also uses the controlled local HTTP 401 probe
from the [authentication fixture repair](../../Ci/Testing/ReviewerAuthFixture.md).
It preserves production TLS and read-only mount checks while removing the
public API dependency from the invalid-key assertion. Actual HTTP rejection,
reader initialization, no source reads and no review output remain required.
Native container execution remains a queue gate.

## Fifteen-slot workflow integration

Tested revision `8992f2299e8f1da4f32057f8f9df7fc0d27e3932` integrates main `05de907b907b010d8bbb88667004f344f4b644cd`, including the fifteen independent account slots from PR #423. Slot selection and secret persistence remain unchanged from main; diagnostics add only their existing coverage artifact. Generated planning conflicts were rebuilt from both merged source claims with the unchanged trusted generator. Sixteen diagnostics, real admission-process slot, workflow-policy and immutable-bundle cases passed in 25.86 seconds. Full-tree path policy passed for 19,634 paths and planning freshness passed. Native container execution, current-head review and merge-group acceptance remain required.

## Spending-limit integration

The main integration retains its live spending monitor, verified remaining allowance and two-attempt cap. Diagnostics continue to drain raw stdout through the bounded pipe parser. A separate private stream retains only validated numeric provider usage for spending receipts; canonical session metadata remains separate. The process fixture now expects two attempts even when source delivery progresses, matching main’s fixed limit. Native container acceptance, current-head review and queue acceptance remain required.

At revision `eb993ad48d29f54550ed1c3e007ec24e03e002d4`, seven diagnostic subprocess scenarios passed in 3.22 seconds, the immutable bundle/client process check passed in 4.05 seconds, and eleven spending-usage/admission process cases passed in 2.76 seconds. Truncated output rejects session admission and retains zero usage; live budget termination remains verified. Scoped Pyright reported zero errors, Black passed, planning freshness passed, and full-tree path policy passed for 19,926 paths. These are local process checks, not native Docker or merge-group acceptance.

The steering follow-up gives usage rows compliant names and separates spending-limit validation from process execution. Scoped steering passed all three changed Python files; twelve diagnostic and spending subprocess cases passed in 3.28 seconds. Spending thresholds and rejection behavior remain unchanged.
