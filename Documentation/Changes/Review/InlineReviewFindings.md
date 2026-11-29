# Native inline findings and advisory approval

## Behavior

The reviewer attaches findings to applicable changed code lines in a native GitHub review.
GitHub shows the code context and a **Resolve conversation** control for authorized users.
Deleted files use the left side of the diff; other findings use the proposed right side.
Findings outside a complete available diff hunk remain in the summary with source links.
Explicit retries omit identical comments already posted by the registered reviewer on that head.
Publication verifies the returned native state, author, and commit before reporting the check conclusion.
Resolving a conversation does not replace a new code review or clear a real defect.

P1 and P2 findings block approval.
P3 suggestions are advisory and can accompany an approving review.
A score below four, partial coverage, or an incomplete scope assessment produces a neutral review without approval.
Those conditions alone no longer produce a change-requesting review.
The prompt requires evidence for blocking defects and excludes speculative risks, optional polish, and unrelated parent work.
Complete coverage, matching scope, a score of at least four, successful current CI, and mergeability still qualify approval.
No protection or merge-queue requirement changes.

Active root, research, Claude, skill, and contributor instructions follow [mention-only requests](MentionOnlyReview.md).
Agents post the configured mention when work is nearly ready, needs approval, or is being prepared for merge.
PR lifecycle events and commits no longer request review.
The legacy review-scope file now follows the same procedure and includes documentation and research changes.
No active tracked instruction invokes the removed review slash command.

## Configuration and inspection

`AccountReview.BlockingPriorities` in the [reviewer registry](../../../.agents/skills/standard-pr-practice/ReviewBot.json) is `["P1", "P2"]`.
The existing minimum score remains four.
The native report records approval eligibility separately from CI readiness.
A fresh mention reassesses a neutral review once approval conditions are ready.
Existing report and mention receipt markers remain unchanged.

The offline publisher preview uses the same payload builder as native publication:

```sh
PYTHONPATH=.github/scripts/Review uv run --locked python -m Publication.BuildReview /tmp/Context.json /tmp/Report.json /tmp/Files.json
```

Use a recorded context, validated model report, and GitHub changed-file inventory with diff patches.
The context must include trusted `settings`, `approval_gate`, and `repository_name` fields.
The command emits JSON only; it does not authenticate, publish, approve, or execute proposed code.

## Verification and remaining evidence

Task `ReviewerInline` records ownership in `Documentation/Planning/Links.json`.
Native project synchronization is unavailable to the current credential.
Fourteen real Git and publisher-process scenarios are added to the existing complete merge-queue suite.
Pinned Black, Ruff, steering, production Pyright, Mypy, and planning freshness checks passed locally.
A production preview of the recorded PR 398 report preserved its native verdict and canonical receipts.
Its omitted patch correctly retained the finding in the summary; this was not a posted review.
No new pytest case has run locally.
Audit `46200887416` stopped at collection because the new publication test module shared an existing basename.
The new suite is renamed to `ReviewPublicationTests.py`; both suites remain enabled.
See [the collection collision](../../Gotchas/Ci/Collection/PytestBasenameCollision.md).
The repaired revision `689bd574eef0bf4a770b30a8d41110b2ebea684a` passed all fourteen publication process scenarios in [audit 46202395085](https://github.com/TryUniCAD/Kit/actions/runs/46202395085).
Its complete-suite report also passed, including the required native platform shards.
[The revision-bound receipt](InlineReviewEvidence.json) lists each scenario.
The complete audit still failed Bandit on two container scratch-path literals; subsequent changes replace that scratch directory with a private container mount.
Current-head remote CI, configured approval, and deployed inline-thread acceptance remain pending.
No live approval, queue acceptance, native CAD acceptance, or rendered documentation conformance is claimed.

See [the API location constraint](../../Gotchas/Review/InlineDiffLocations.md)
and [the reviewer guide](../../Tasks/AccountReviewer.md).
