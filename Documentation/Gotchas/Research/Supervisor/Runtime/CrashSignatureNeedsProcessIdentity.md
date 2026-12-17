# A crash code does not identify a retry exemption

## Expectation

A familiar access-violation exit code can appear sufficient to exempt a startup failure.

## Actual behavior

The code does not identify the faulting module, offset, application version, or native process lifetime.
A process ID can also be reused.
Some historical pre-attachment failures have no matching retained WER report.
The Run11 fallback lifetime records a live attachment failure, not an unexpected exit.

## Workaround

For signature-based historical reclassification, require an exact WER signature and its report path and SHA-256.
Link the report identifier to application-error event 1000.
Require that event's process ID and creation time to match the failed lifetime.
Require a single successful retry of the same manifest and phase.
Keep historical failures counted when this evidence is missing.
Future observations can use the separately recorded single-successful-retry policy without asserting a crash signature.
That policy still requires process identity and excludes failed retries and repeated exits within its 600-second window.
Retain original fallback entries when a reviewed receipt changes their effective classification.
See [bounded recovery](../../../../../re/automation/Operations/CaptureGuard/KnownStartupRecovery.md).
