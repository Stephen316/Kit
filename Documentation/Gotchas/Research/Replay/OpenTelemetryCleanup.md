# Successful open telemetry failure cleanup

## Expectation

A successfully opened document reaches its caller, which owns closing it.

## Actual behavior

An exception from telemetry in a finally block cancels the successful return.
The caller never receives the opened document and cannot close it.
Configured integration review identified this failure path in PR #493.

## Workaround

The emitter invokes identity-checked owned-document cleanup before propagating a telemetry failure after success.
It retains both errors if cleanup also fails and leaves the existing failed-open cleanup path intact.
The telemetry process probe exercises this boundary without starting CAD.
