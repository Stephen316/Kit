# Read scoreboard preserves both refusal reasons

When strict and partial reads both refuse a pinned file, the scoreboard records both reasons in `Scoreboard.json`.
Read `strict_rejection` for the strict refusal and `partial_rejection` for the partial refusal.
The file retains the `rejected` outcome.
The summary counts the file in `strict_refusals`, even when partial mode produces no document.

Run the existing [scoreboard command](ReadScoreboard.md) to produce the JSON and Markdown reports.
The scoreboard measures the pinned readers' reported outcomes.
Byte ownership, semantic qualification, and native application acceptance remain outside this report's scope.

Syntax parsing passed for all three changed Python files, and the staged diff passed `git diff --check`.
The existing CLI regression now checks both fields and the summary totals with pinned F3D and F3Z inputs.
Hosted execution of the process regression is pending.

See the [dual refusal gotcha](../../../Gotchas/Research/Offline/ScoreboardDualReadRefusals.md) for the prior reporting behavior.
