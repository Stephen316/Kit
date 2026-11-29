# Neutral reassessments must withdraw earlier app approvals

A new COMMENT review does not revoke an earlier APPROVED review.
A neutral check conclusion alone therefore cannot express that the app's latest assessment is ineligible for approval.

Before posting a neutral review, the publisher dismisses its own prior APPROVED reviews on that PR.
It verifies the returned author, review identity, commit and DISMISSED state.
It does not dismiss another reviewer's approval.
If dismissal cannot be verified, the app posts REQUEST_CHANGES with the explicit approval-withdrawal reason, preventing its prior approval from remaining decisive.
A normal blocking review already withdraws the app's earlier approval through that native verdict.
If GitHub also refuses that review, publication fails rather than reporting a successful replacement.
GitHub's protected-branch dismissal permissions remain independently enforced.

See [GitHub review dismissal](https://docs.github.com/en/rest/pulls/reviews#dismiss-a-review-for-a-pull-request).
Live API acceptance remains pending; payload-only previews do not establish this behavior.
