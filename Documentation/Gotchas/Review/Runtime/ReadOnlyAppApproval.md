# App installation permissions control approval eligibility

An actual native app approval can appear while GitHub still requests an eligible approving review.
Review node `PRR_kwDOTqO1f88AAAABa8IZaw` had state `APPROVED` and `authorCanPushToRepository: false` on head `b6f30b6fc762d73730af1ea14b28de94a09d419d`.
The installed app had Contents Read permission.

The owner changed the app installation to Contents Read and write and accepted the update.
The same review then reported `authorCanPushToRepository: true`, and GitHub reported `reviewDecision: APPROVED`.
The PR entered the merge queue without another review or publisher-token permission change.
The publisher token retained Contents Read permission.

Set the app installation permission, accept its update, and verify GitHub's review decision separately from the native approval state.
The installation permission permits code pushes; the reviewer performs no code push and provides no GitHub credential to the model.
Code-owner, last-push and native queue requirements remain independently enforced.
