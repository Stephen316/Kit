# Repository policy

## Purpose

This page summarizes contributor boundaries.
The authoritative workflow is [standard-pr-practice](../../../.agents/skills/standard-pr-practice/SKILL.md).
Read its complete standards index and applicable rules before changing the repository.

## Work isolation

Use an isolated worktree and a separate PR for each task.
Preserve user-owned changes.
Do not commit or push directly to the code repository's `main` branch.
Push task branches with `--no-verify`.
Run tests only in remote CI.
Unit tests are prohibited by repository policy.

## Code paths

Path policies scan the complete tracked tree in PR and merge-group CI.
File stems use PascalCase ASCII letters without digits.
Directories contain at most 32 direct tracked files.
Internal directories under `src/`, `tools/`, `typings/`, and `tests/` also use PascalCase ASCII letters without digits.
The code roots retain their conventional spelling.

Existing public package identities and the external `defusedxml` stub identity retain their exact lowercase names.
The [compatibility directory list](../../../tools/Policy/CompatDirs.py) records each allowed path.
An exception applies only to that directory.
Its internal descendants must pass the directory rule.
New lowercase packages cannot inherit an exception from a public ancestor.

Use the complete index scan after staging path changes:

```sh
uv run python -m tools.Policy.CheckPaths
```

The checker reports `PTH001` for filenames, `PTH002` for directory density, and `PTH003` for internal directory names.
The [directory migration](../../Changes/Policy/CodeDirectoryCasing.md) describes the renamed internal packages.
See [directory casing coverage](../../Gotchas/Authoring/FileChecksMissDirectoryCasing.md) before interpreting older full-tree results.

## Documentation

Each repository addition requires a new [change entry](../../Changes/Index.md).
Update the related guide in the same PR.
Record each new [gotcha](../../Gotchas/README.md) in a separate file.
Link new entries in the PR. The directory listings include them automatically.
Use the [writing rules](../../Standards/WritingRules.md) for maintained documentation.
Record standards gaps without claiming unsupported conformance.

Generated pages receive the same technical and language review as manual pages.
Do not overwrite maintained text with an unchecked export.
Preserve the provenance record and license notices.

## Review and CI

Read each entry in `Reviewers` from [ReviewBot.json](../../../.agents/skills/standard-pr-practice/ReviewBot.json).
Use its configured identity, report names, and trigger.
Review is mention only; opening or updating a PR does not start model review.
When work is nearly ready, needs approval, or is being prepared for merge, post one complete `AccountReview.MentionCommands` entry as a new PR comment.
Check for an existing current-head request before posting; request again after material repairs are ready.
Do not invoke removed reviewers or slash commands.
Verify each responding account or app and reviewed SHA.
Fix or answer P1 and P2 findings from top-level and inline reports with evidence.
P3 suggestions remain visible and advisory; independently enforced conversation-resolution rules still apply.
Missing or invalid configuration blocks readiness.
Do not guess a trigger or use an unconfigured fallback.

All applicable CI must pass on the current revision.
Register each CI workflow and job in the [CI allowlist](../../../.github/scripts/CiAllowlist.cjs) for its validation phase.
Keep automated review out of those workflows and the allowlist.
The [PR diff breakdown](DiffBreakdown.md) shows reviewable lines by category and excludes documentation and `re/` lines.
Reviewer approval and CI health are separate facts.
Every configured reviewer must pass all its native reports and submit an actual `APPROVED` review on the current head.
Missing, pending, failed, stale, or dismissed evidence blocks readiness.
Independently enforced repository requirements can add other blockers.
Report those requirements separately from unavailable review evidence.

## Merge queue

PR checks do not establish merge-group acceptance.
Heavy acceptance and security checks run on the queue candidate.
The checked-in queue configuration does not prove that live GitHub protections match it.
Inspect the live requirements before authorized enrollment.

Only an explicit merge request from a verified repository administrator authorizes queue enrollment or merge.
Keep every applicable check enabled.
Do not bypass failed or pending acceptance.

## Product acceptance

Production conversion must remain independent of CAD applications.
Output must not use unrelated donor bytes.
The [Fusion donor data ban](../Research/FusionDonorBan.md) lists banned data and the review checklist.
Lossless acceptance requires geometry, history, editability, and target-application evidence.
The research exemption under `re/` does not waive those product requirements.

## Related information

- [Contribution workflow](../Overview/Contributing.md)
- [Merge queue operations](../../../MergeQueue.md)
- [Security policy](../../../.github/SECURITY.md)
- [Documentation review](../../Maintenance/Review.md)
