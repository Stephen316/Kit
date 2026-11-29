# Generated views can exhaust complete source context

Expected: unchanged planning generators can supply trustworthy coverage when their generated output does not fit in review context.

Observed: PR #409 at `6d0b5ef0eaf6b7d86711422e63f6946a27efa4ac` retained partial coverage for `DependencyTiers.svg`, `Gantt.svg` and `Tasks.md` even though the two BoardData files rebuilt exactly.
Only the two BoardData paths were eligible for reconstruction, while the three remaining views consumed their before, after and target source budgets.
The current review reported no concrete blocking defect but correctly withheld approval.

The bounded repair adds those three explicit paths to the existing exact reconstruction mechanism.
It still requires a current trusted base, unchanged generator and dependencies, fully supplied changed inputs, regular Git files, and actual byte equality before and after.
Increasing source limits or attaching hashes alone cannot establish coverage.

See [behavior and verification](../../../Changes/Review/GeneratedViewCoverage.md) and the [native review](https://github.com/TryUniCAD/Kit/pull/409#pullrequestreview-6103121445).

The first PR #414 review also omitted `Tasks.md` while the extension itself awaited deployment.
A small observation added to the shared PR inventory required three complete 50 KB inventory snapshots.
The follow-up preserves that historical inventory byte-for-byte and stores the live bounded observation in `Documentation/Planning/ViewReviewObservation.json`, explicitly linked from the task record.
The old observation remains pinned at `1f57a328cdeb0c14790c9b1207df82cc741c4538`.
This preserves ownership and dated evidence while removing unrelated source duplication; it changes neither source caps nor the coverage gate.

After main integration, PR #398 also omitted Manifest.json and PR #409 omitted Gantt.html. Exact reconstruction eligibility must cover those explicit outputs before claiming that this repair clears their full coverage gaps. Neither an earlier three-view receipt nor a generated filename alone establishes coverage of these additional files.

Combining the view fixture with lossless sharing of identical target snapshots changes its pressure calculation. Counting a duplicated target that the collector can share leaves enough room for some raw views, so the test no longer exercises their reconstruction or tamper refusal. Size the pressure input using the shared representation while retaining all seven receipt assertions and every tamper refusal assertion. The initial combined run at `e2fb7bd59671af6053bb898d9eea67c1b463f815` exposed this interaction: 24 process cases passed and two pressure cases failed.

Queue candidate `eba7e9a5ba714678c11b4172dbfded7f2d036f79` exposed the same sizing assumption in `ReviewContextBudgetTests.py`. Its two identical 145,000-byte targets could now be shared, so the old input no longer required omission. The fixture sizes pressure after sharing and retains its original encoded-limit, incomplete-coverage and explicit-omission assertions. The production collector and its limits remain unchanged.
