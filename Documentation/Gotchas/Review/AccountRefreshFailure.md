# An account login can fail refresh after successful reviews

The deployed runtime completed real reviews, then [run 46181042194](https://github.com/TryUniCAD/Kit/actions/runs/46181042194) failed with the safe classification `account refresh failed`.
The existing local login reproduced the same failure in an isolated, tool-free call.
A future token expiry timestamp did not establish that the session could still refresh.
The safe classification does not identify whether revocation, reuse or another server-side condition caused the failure.

Pause new review admission during recovery and preserve active credential persistence.
Create a fresh dedicated account login, validate it with the configured model, and store the resulting bundle privately in the protected environment.
Do not reuse the CI login for ordinary local work.
Verify hosted execution after restoring admission and retain failed native reports until a real reassessment replaces them.

The owner created a separate login; an isolated configured-model call succeeded for the same account, and the environment secret was updated at `2026-11-28T19:46:18Z` without displaying credentials.
[Recovery job 141097028350](https://github.com/TryUniCAD/Kit/actions/runs/46183035457/job/141097028350) subsequently passed model execution, refreshed-login persistence and native review publication.
The app correctly continued to withhold approval because the deployed source collector omitted generated planning output; that separate limitation is addressed in PR #408.
