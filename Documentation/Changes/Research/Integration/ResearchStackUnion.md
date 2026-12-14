# Research stack consolidation

This integration combines the pinned heads of PRs #536, #538, #539, #540, #541, #543, #545, #548, #554, #557 and #561 on current main. It retains both investigator follow-up branches, including runtime metadata admission and SQLite contention recovery. The source branches and their historical evidence remain unchanged.

The investigator sparse checkout includes the runtime fingerprint metadata while retaining the later source-preparation custody and recovery implementation. Planning views must be regenerated from the combined register. Existing feature owners, qualification exits, failures and native acceptance blockers remain in their source records; consolidation does not establish CAD acceptance.

GitHub Projects synchronization was attempted but the project item query failed with an API rate limit. The affected existing task cards remain unverified and their delivery links and status require a retry. Current-head CI, configured review and merge-group acceptance remain outstanding.

The replacement is [PR #600](https://github.com/TryUniCAD/Kit/pull/600). A real interrupted source-preparation fixture exposed missing required runtime metadata; the fixture now includes both tracked metadata files without relaxing runtime admission. [Gotcha](../../../Gotchas/Research/Investigator/SourcePreparationFixtureMetadata.md).

On the working tree based on `e7dfc8f0b04883ea301cc8666d26380420c7c0fd`, the Python 3.14 source-preparation recovery smoke passed after the fixture repair. The runtime metadata process acceptance, planning freshness check, vendor binary path guard and independent SQLite admission and commit probes also passed. Earlier source-preparation attempts failed on Python 3.13 supervision requirements and then on missing fixture metadata; neither failure is treated as a pass. Full current-head CI and native qualification remain pending.

The first hosted collection and path checks found duplicate process-module basenames and six overflowing documentation directories. The affected source modules now have unique names, newly added documentation is grouped into focused directories with links updated, and the full-tree path policy passes. The native startup helper imports its fixture from the defining module; the focused Mypy check passes. Full hosted checks remain required.
