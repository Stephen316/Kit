# Research stack consolidation

This integration combines the pinned heads of PRs #536, #538, #539, #540, #541, #543, #545, #548, #554, #557 and #561 on current main. It retains both branches after #554, including runtime metadata admission and SQLite contention recovery. The source branches and their historical evidence remain unchanged.

The investigator sparse checkout includes the runtime fingerprint metadata while retaining the later source-preparation custody and recovery implementation. Planning views must be regenerated from the combined register. Existing feature owners, qualification exits, failures and native acceptance blockers remain in their source records; consolidation does not establish CAD acceptance.

GitHub Projects synchronization was attempted but the project item query failed with an API rate limit. The affected existing task cards remain unverified and their delivery links and status require a retry. Current-head CI, configured review and merge-group acceptance remain outstanding.
