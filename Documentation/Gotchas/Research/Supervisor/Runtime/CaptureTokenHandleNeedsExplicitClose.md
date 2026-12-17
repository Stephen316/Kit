# Capture token handles need explicit closure

## Expectation

A token returned by `win32security.OpenProcessToken` can appear usable in a Python `with` statement.

## Actual behavior

The installed pywin32 token handle rejects that use with `TypeError` because its context-manager methods are absent.
The initial profile refusal replay exposed this failure before any registry mutation.

## Workaround

Use `try` and `finally` with `token.Close()` when reading the token SID.
The corrected real-process profile replay passed all three refusal cases.
See [the profile procedure](../../../../../re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md).
