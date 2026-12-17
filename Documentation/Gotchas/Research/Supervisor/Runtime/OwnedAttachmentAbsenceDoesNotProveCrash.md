# Owned attachment absence does not prove a native crash

## Expectation

A failed attachment can appear to mean that the application exited or rejected COM calls.

## Actual behavior

The recorded reopen failure reported 577 missing owned ROT lookups, zero rejected calls, and a live native process.
The schedule recorded five concurrent attachments elsewhere in the batch.
These facts do not establish the underlying registration failure cause.
The subsequent forced cleanup does not establish an earlier unexpected exit.

## Workaround

Keep missing registration, rejected calls, identity mismatch, timeout, unexpected exit, and planned cleanup separate.
Require exact lifetime and attachment evidence for recovery.
Retain the global fallback until a fresh fix-bearing native canary qualifies the requested rung.
See the [incident and recovery procedure](../../../../../re/automation/Operations/CaptureGuard/CeilingRecovery.md).

Run11 used staggered admission with at most two instances starting concurrently.
Its timestamped failure-window samples do not establish physical or system commit exhaustion.
Aggregate memory history does not replace those samples.

Future retained workers collect passive [attachment diagnostics](../../../../../re/automation/Operations/CaptureGuard/RotAttachment.md).
Caller-desktop window enumeration cannot prove that the owned process has no dialog on another desktop.
A pending or failed ROT inventory cannot prove that its moniker is absent.
Keep raw titles and ROT display names local because they can contain private paths.
