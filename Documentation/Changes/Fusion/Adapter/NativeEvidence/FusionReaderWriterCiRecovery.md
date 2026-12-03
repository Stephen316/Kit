# Restore pull request CI for the Fusion reader writer delivery

The parent integration at `44f63dbc8be393b85e7a9b23b31ff944d2660823` restored ordinary checks for [PR #441](https://github.com/TryUniCAD/Kit/pull/441).
The parent and the previous head remain in the branch history.
See the [missing checks gotcha](../../../../Gotchas/Ci/Scheduling/UnstackedPullRequestChecks.md) for the observed scheduling failure.

The restored checks exposed four failures in the integration test sources.

- [Mypy](https://github.com/TryUniCAD/Kit/actions/runs/46747541604/job/143001359021) and [Pyright](https://github.com/TryUniCAD/Kit/actions/runs/46747541604/job/143001359054) needed a string set annotation for the metric receipt fixture.
- [Black](https://github.com/TryUniCAD/Kit/actions/runs/46747541604/job/143001358517) required formatting in the span plan tests.
- [Path policy](https://github.com/TryUniCAD/Kit/actions/runs/46747540967/job/143001355500) required moving the cuboid re-encoding tests under the focused `Reencoding` folder.

The repair preserves the expected values, fixture custody checks, and existing assertions.
The same test suite discovers the moved process cases.
Native CAD acceptance remains separate from these checks.

All ten selected span plan, receipt refusal, and cuboid re-encoding integration cases passed in 100.03 seconds with CPython 3.14.6.
Black 26.10.1 passed on all four affected Python files.
The full-tree path policy passed on 21,325 paths.
Hosted checks on the repair revision remain pending.

## Parent conflict repair

The subsequent conflict repair integrates parent `154f334d362c7d391c340b29b32a64b5591b6bd8` while retaining both published histories.
It regenerates the planning manifest from the reconciled source registers.
The combined adapter change directory contained 39 direct files, above the 32-file limit.
Seven delivery-owned entries now use focused `Preparation` and `Publication` folders, with their maintained links updated.

The full-tree path policy passed on 21,586 paths.
All 19 generated planning views match their source registers.
All ten selected span plan, receipt refusal, and cuboid re-encoding integration cases passed in 70.19 seconds on CPython 3.14.6.
The 34 local links in the seven moved entries resolve to tracked repository paths.
This conflict repair makes no new native CAD acceptance claim.

The final integration also includes parent `7e9f65352f8ecba35de2b57fcee29c19bedd4329` and retains both offset-reader documentation updates.
Its eleven selected integration cases passed in 101.60 seconds on CPython 3.14.6.
These cases include the real reader-process regression for the unchanged unsupported-offset diagnostic and qualification fields.
