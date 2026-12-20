# Repair dispatcher failure evidence

When an exception escapes the registry dispatch loop, inspect the last line of
`Repairs/DispatchFailures.jsonl` before restarting. Each record includes UTC time,
exception class, available numeric OS errors, dispatcher frame locations and
the IDs, numbers and completion flags of tracked repair attempts. Compare these
with the attempt logs and verify process exit before supervised recovery.

The record omits exception text, command arguments, external frames and ticket
contents. An OS failure while appending sends the same record to standard error
when available. Recording is best effort. A blocked disk can delay recording,
and abrupt process termination can prevent it. The original exception still
propagates after executor shutdown. No retry or lock policy changes.

In two offline Windows process runs a synthetic worker remained busy while the
dispatcher read malformed class JSON. A second process observed the diagnostic,
failed to take the real dispatch lock, released the worker, then acquired the
lock after the original JSON error propagated. Both the normal append and a
directory in place of the log file passed. Neither output contained the injected
payload. The initiating live failure is unknown. A service running an older
revision requires a supervised rollout to emit these records.

A separate startup replay with corrupt dispatch state recorded the local
initialization frame and no attempts. The command exited unsuccessfully,
preserved the input, then exited cleanly on a valid empty state without
changing the earlier diagnostic.
