# Recover owned SOLIDWORKS catalogue captures

Use the existing [catalogue authoring command](ResearchCommandLine.md#author-new-catalogue-samples) and its native host requirements.
This guide covers fresh-process capture recovery; it does not add a command or change scheduled model inputs.

Fresh-process captures retry the first lost COM/RPC session in a new owned process, within the job's existing total attempt budget.
Unrelated runner failures and shutdown timeouts do not consume the separate RPC recovery allowance.
A repeated RPC loss rejects the job.

Captures retry a shutdown timeout only after confirming owned-process cleanup.
Inspect native logs, owner receipts and separate attempt directories under `NativeAttempts`.
Forced cleanup does not qualify a capture for decoding, and a failed attempt does not release dependent decoders.
Retain failed runs and use a fresh directory when verifying a changed worker on the same case parameters.
Recovery does not terminate an existing interactive application or restart a persistent document-reopen owner.

See [capture recovery behavior](../Changes/Research/Supervisor/Catalogue/SolidWorksCaptureRecovery.md), [attempt accounting](../Changes/Research/Supervisor/Catalogue/SolidWorksRpcAttemptHistory.md) and [catalogue shutdown](../Changes/Research/Supervisor/Catalogue/SolidWorksCaptureShutdown.md).
The process fixture verifies controller, supervisor and owned child behavior without live COM or SOLIDWORKS.
Live Windows launcher, vendor application and native CAD acceptance remain pending.
