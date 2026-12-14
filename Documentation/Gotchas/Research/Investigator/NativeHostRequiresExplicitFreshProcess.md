# Native host admission requires explicit fresh-process mode

Expected: an installed large-batch host profile supplies independent verification.

Observed: the generic profile supplies executable and interop paths without `verification_mode`.
That omission can select document reopening instead of independent fresh-process verification.
The completed qualification run retained a separate host profile with explicit fresh-process mode.

Use the exact qualified private profile and pin its bytes with `host_sha256`.
Refuse native scheduling when the profile changes or lacks `fresh_process` mode.
Keep its private paths and environment values outside model input and repository artifacts.
