# Mention acknowledgement waits for job admission

A GitHub Actions reviewer cannot react at webhook receipt before its authorized runner job starts.
The dispatcher and protected admission run before the app can obtain a reaction token.
The source-preparation job posts eyes before collecting source or waiting for the serialized account runtime.
Runner scheduling, checkout, permission checks, and setup can therefore delay the reaction.

For [the PR 409 command](https://github.com/TryUniCAD/Kit/pull/409#issuecomment-7247353908), posting occurred at `2026-11-28T23:19:31Z`.
The registered app added eyes at `2026-11-28T23:20:57Z`, an observed 86-second delay.
[The protected run](https://github.com/TryUniCAD/Kit/actions/runs/46201049357) recorded successful acknowledgement before source preparation completed.
That reaction proves acknowledgement, not completed model execution or approval.

Inspect the comment dispatcher and protected admission before assuming the model is running.
Do not post repeated commands while an acknowledged request is active.
Closed PRs are not eligible for review.
Do not infer an older comment's admission reason from the PR's later state without its timestamped run evidence.
