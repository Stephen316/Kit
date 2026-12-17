# Recover the resident reader after claim cancellation

An active cancelled claim previously stopped the shared SOLIDWORKS reader and left a lifetime cancellation flag. Healthy queued claims then failed without reaching the decoder.

The catalogue owner now replaces that stopped reader before executing the next live claim. It closes the old client and memory observer first, initializes a new bounded reader, checks its SDK revision and complete source-state digest, and checks the waiting claim again. The ready frame adds `reader_state_sha256`, covering the existing SDK, format-data and reader-tool snapshot. Cancelled work still cannot publish a result. Abandoned queued claims still fail before decoder execution. Fatal reader errors and memory failures retain their existing refusal behavior.

No configuration change is required. The mailbox endpoint identity remains fixed for waiting clients. Each result records the actual reader process identity. `SolidworksReaderSession.json` adds `endpoint_identity` and `cancellations`; the latter retains each cancelled reader PID and reason. Request counts and peak memory span replacement processes. Each process still initializes its reader once.

## Verification

On native Windows with Python 3.14.6, the extended `ReaderSessionFixtures/ClaimScenario.py` failed before the fix with `resident reader stopped after an active claim was cancelled`. The same process probe passed after the fix for an explicit pool pause and a terminated active worker. In each case a healthy request already queued in the same mailbox completed. The probe also retained abandoned-claim refusal, later healthy requests, mailbox settlement and clean shutdown checks. A replacement with changed source identity was rejected before queued work started. The existing shared-suite entry is `tests/CliResearch/ReaderSession/ClaimTests.py`.

The real reader budget process probe passed initialization measurement, startup refusal, reserve overflow, unchanged saved configuration and clean shutdown. The client process probe passed three requests, occupied-output refusal and matching decode hashes. Its separate interrupted-owner probe passed cleanup with zero requests. The stalled-input process probe passed bounded termination and cleanup. No vendor application or live campaign was used for these probes. The [process evidence](../../../../../re/automation/Acceptance/ReaderClaimRecovery/ProcessEvidence.json) binds these observations to source hashes and records the local harness limitations.

This repairs cancellation propagation. It does not repair or explain a missed controller heartbeat, restore terminal failed jobs, change attempt accounting or establish CAD semantic acceptance. See the [cancellation gotcha](../../../../Gotchas/Research/Supervisor/Readers/ClaimCancellationPoisonsQueue.md).
