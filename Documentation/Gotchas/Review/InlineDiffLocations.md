# Native review comments require diff locations

A source file link in a review summary does not create a resolvable GitHub conversation.
Native review comments require a path, a valid diff line, and its left or right side.
A positive source line can still be outside the visible diff.
The publisher admits locations only from complete hunks in the current GitHub changed-file inventory.
Absent patches, truncated hunks, and out-of-diff locations retain summary findings without inventing anchors.
Deleted files use before-version line numbers and the left side.

The publisher rechecks the head and live base before sending the revision-bound native review.
It publishes the native check after verifying the actual review identity and revision.
Only identical current-head comments from the configured account are deduplicated.
Older threads remain available for manual resolution.

See GitHub's [review API](https://docs.github.com/en/rest/pulls/reviews#create-a-review-for-a-pull-request)
and [conversation resolution](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/commenting-on-a-pull-request#resolving-conversations).
