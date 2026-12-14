# SOLIDWORKS cleanup can hide the original native exception

Expected behavior: a failed native phase publishes its last stage and original exception before cleanup.

Observed behavior: CD5 worker logs reported RPC error `0x800706BA`, but failed cases had no first-phase timing receipt.
The timing recorder called `app.GetProcessID()` during publication.
The outer cleanup then called `SetUserPreferenceToggle`.
Both calls can fail after the native interface becomes unavailable, replacing the earlier exception.
The retained logs cannot identify the original failing API.

Cache the process identity before work and publish failure diagnostics without a native call.
Keep secondary publication and restoration errors visible while preserving an existing primary exception.
Continue to reject cleanup failure after otherwise successful work.

The [diagnostic change](../../../Changes/Research/Encoder/Desktop/SolidWorksFailureDiagnostics.md) records the cases and compiler-bound verification.
Native reproduction with the repaired diagnostics remains required before assigning a recipe or API cause.
