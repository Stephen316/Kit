# Apply proportionate review acceptance

The reviewer applies a materiality threshold to findings, scope and necessary context.
Blocking findings must identify affected behavior, a supported trigger and practical impact.
Speculative concerns and minor historical, wording or checklist discrepancies remain advisory.
Small supporting documentation and verification edits fit the bounded delivery.

Optional context, exhaustive caller enumeration and proof of every edge case are not approval prerequisites.
A missing material contract, omitted changed source or mandatory acceptance evidence still blocks approval.
Exact generated reconstruction requirements remain in force.
The minimum score remains four. Revision, draft, conflict and security checks remain enforced. The later latency-target change removes five-minute expiry.
Code approval no longer waits for CI; all applicable CI and native queue gates still apply before merge.
A fully assessed change without actionable findings normally scores five; advisory-only findings normally score four.

The prompt takes effect only after merge to the protected default branch.
Formatting and remote CI verify repository integration; live model calibration remains a separate post-merge observation.
This change does not repair source-budget omissions addressed in separate PRs.

## Authorization and process acceptance

Repository-policy administrator jdharcourt explicitly requested code approval before CI completes in this task.
The request was: “it should approve if sound even if ci is not finished”.
The same request retains CI enforcement before merge.
This is an explicit change to the former CI approval prerequisite, rather than an inferred exception.

Eight recorded-transport integration cases execute the production Publish.py process and its gh subprocess boundary.
Pending and failed CI permit eligible approval and a successful native review check.
Drafts, conflicts, unknown mergeability and incomplete coverage publish neutral reviews.
The original expiry case is superseded by the latency-target change: reviews past the target now remain eligible.
A stale head rejects publication without creating a review.
All eight cases passed locally; remote suite execution remains required through the existing queue planner and shards.
These fixtures do not call live GitHub or execute a model.

Five queued-comment cases execute the actual `PollMentions.py` process through a recorded GitHub CLI transport. A still-authorized command emits the protected request. Initial admission rejects edited, deleted, already handled and newly unauthorized commands without emitting the request or review input. Queued reloads preserve the [handled receipt reuse path](QueuedReceiptReuse.md). These cases verify the live reauthorization contract after account-queue waiting; they do not claim live GitHub acceptance. All five passed locally in 4.23 seconds. The existing workflow propagates polling failure and preparation requires its emitted request file.
