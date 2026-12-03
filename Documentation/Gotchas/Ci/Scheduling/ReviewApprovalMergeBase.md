# Matching review heads do not establish current merge-base approval

PR #435 had a matching-head bot approval and all 73 visible checks passed.
Queue enrollment still failed because GitHub considered that approval stale after the merge base changed through PR #452.
The head SHA alone did not establish the platform approval requirement.

Integrate current main and request review again on the resulting head.
Verify actual queue enrollment separately from enabled auto-merge.
Retain every candidate acceptance gate; do not bypass the last-push or review requirements.
