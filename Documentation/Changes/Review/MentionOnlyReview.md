# Mention-only account review

The reviewer runs only after an authorized whole-command mention on an open same-repository PR.
Agents request it when bounded work is nearly ready, needs approval, or is being prepared for merge.
The exact command and registered identities live only in the [reviewer registry](../../../.agents/skills/standard-pr-practice/ReviewBot.json).

Opening, reopening, pushing, editing, draft transitions, and ready-for-review events do not trigger model execution.
The protected worker has no push or schedule trigger and accepts only a specific comment dispatch.
Bare PR, forced PR, and legacy CI-run dispatches are removed.
Read-only admission verifies the original commenter and live permission before protected jobs start.
Only issue comments retain the existing owner-approved metadata-dispatch exception.
Queued duplicate dispatches recheck native mention receipts before restoring account credentials.

After material repairs are ready, agents post a fresh mention for the new head.
A fresh mention can reassess the same head after CI passes if a previous review could not approve.
Before posting, inspect the current head for an existing queued or running request.
New commits invalidate stale approvals without automatically spending a model review.
P1/P2 findings, source coverage, score, identity, CI, and mergeability retain the policy described in [inline findings](InlineReviewFindings.md).

Acknowledgement runs after authorization and before source collection.
It can wait for GitHub-hosted job admission and setup; see [reaction timing](../../Gotchas/Review/MentionAcknowledgementDelay.md).
Reactions describe progress; the verified native review and report establish the result.

The real admission-process suite now rejects schedule, push, raw workflow dispatch, and PR-target events.
The existing complete remote suite owns process regression execution.
Current-head CI, configured review, and deployed mention-only acceptance remain pending.
No unsolicited-production-trigger removal is claimed before this delivery merges and deploys.

## Requested latency target

Task `ReviewerLatency` separately tracks immediate acknowledgement and startup with a five-minute review deadline.
The current GitHub-hosted runtime does not establish those timing guarantees.
Selecting serverless hosting versus continued Actions is pending with the owner.
This change does not claim a new hosting deployment, a five-minute total deadline, or a guaranteed one-second start.
