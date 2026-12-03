---
name: standard-pr-practice
description: "Activate for every task in this repository, including investigation, documentation, skill edits, implementation, and PR follow-up. Apply Kit standards and carry authorized changes through an isolated worktree and their own PR, remote CI, configured reviewer follow-up, and conflict repair. Merge only on an explicit request from a verified repository administrator once every current-revision gate passes."
license: MIT
---

# Standard PR Practice

Activate this skill before every repository task, including work on this skill itself. Apply the sections relevant to the requested work; activation does not by itself authorize edits, publication, messages, or merging.

For an authorized repository change, implement the user's requested change, open its own scoped PR, clear every existing readiness gate on the current remote revision, and leave it open unless a verified repository administrator explicitly asks the agent to merge it. Stay with it through verified PR readiness, an authorized merge, or a specific external or authorization blocker. Do the work in the active task; do not stop at a plan, diagnosis, first push, or PR link.

This incorporates CI repair, review follow-up, and merge-conflict resolution; no separate skills need to be installed or invoked. Read [ReviewBot.json](ReviewBot.json) at activation and again before requesting review. Its `Reviewers` array is the sole source of reviewer identities, native report names, and trigger configuration. Reviews run only after an authorized mention. When work is nearly ready, needs approval, or is being prepared for merge, post one exact command from `AccountReview.MentionCommands` as the whole new PR comment. The commenter must have current write, maintain, or admin permission. Check for an existing current-head request before posting; request again after material repairs are ready or a prior neutral review needs reassessment after its blocker is resolved. Opening, pushing, editing, ready-for-review transitions and scheduled scans do not start reviews. A workflow dispatch retry must identify an authorized unhandled mention with input `comment`; no bare PR or legacy CI input is supported. Follow the review timing below and never invoke a removed reviewer as a fallback. Add or change reviewers in that file alone. Missing, invalid, or empty configuration is a blocker, never permission to guess a trigger. Keep reviewer brands, handles, app slugs, account IDs, report names, and wake words out of other instructions, scripts, tests, and docs. All configured reviewers must pass their native reports and submit an actual `APPROVED` review on the current head before the PR is ready. Address every finding from every verified account or app, including top-level and advisory reports. Do not invoke an unconfigured fallback. Report independently enforced repository requirements separately. The canonical skill lives in `.agents/skills/standard-pr-practice`; Claude Code follows the root `CLAUDE.md` link to that same canonical skill. This repo does not register a separate native Claude Code slash command; use the plain-text request `use standard-pr-practice to <requested change>`. Keep one repository source rather than separate global Codex or Claude Code copies.

## Review coverage and bounded delivery

Assess the claimed bounded PR delivery separately from unfinished parent scopes.
Explicitly unclaimed acceptance stages do not alone establish a defect or scope mismatch.
Preserve every applicable evidence obligation and do not claim broader acceptance.
A review acceptance fixture does not need its own future app approval before its code repair can be assessed.

Large generated planning outputs count as covered only when the trusted host rebuilds
both previous and proposed bytes with the unchanged default-branch generator,
unchanged remaining dependencies and fully supplied changed inputs.
The live base and merge base must match that trusted revision.
Retain revision, byte-count and hash receipts; hashes alone do not prove reconstruction.
Changed generators, unsupported inputs, stale bases, incomplete input coverage and
any byte mismatch retain partial coverage and block automatic approval.
The model still assesses semantics and every other readiness gate remains required.

Publish reviews with the actual native verdict, a score out of five, explicit coverage,
findings grouped by P1/P2/P3 and collapsible revision and approval verification.
Preserve the final canonical mention and snapshot receipts used for deduplication.
Attach applicable findings to native diff conversations with code context and resolution controls.
P1 and P2 findings block approval; P3 suggestions are advisory and may accompany approval.
Require concrete evidence for blocking defects rather than optional polish or speculative concerns.
Coverage, scope, minimum score, identity and revision checks still qualify approval. CI is an independent merge gate and does not block code approval.
The owner authorized adaptive diff-focused review on 2026-11-30. When the trusted
registry selects `ReviewMode: adaptive-diff`, completeness means completion of the
declared budget-sized diff assessment. Such a review may approve without reading
every whole file, provided its immutable scope delivery is verified, its actual
model assessment qualifies, and every other approval gate passes. Publish selected
file counts and excerpt limitations. Never claim excluded source was reviewed or
that approval proves absence of bugs. Full-source mode retains its complete-source
receipt requirements. A low score or unavailable reliable verdict still produces
a nonapproving completed outcome; budget exhaustion alone must not discard a valid
completed verdict or blocking findings. The per-run allowance is 120 cents and the
shared daily allowance is 10000 cents, with parallel live reservations retained.
Fit scope before model execution, reserving final-answer and client overhead
capacity. Use one low-effort pass at the default service tier, with no source
browsing, continuation or automatic transport retry. Finalize every scoped run
with an explicit completed outcome while preserving qualified verdicts and real
findings. The daily pool may still refuse admission. Integrity, semantic evidence
and approval requirements remain independent of execution completion.

On 2026-12-01 the owner explicitly required completed 5/5 adaptive reviews with
no blocking findings to approve based on new and changed code. Missing or partial
context, planning inputs, references and acceptance evidence must be disclosed,
but do not alone block that scoped code approval. This exception overrides
complete-source, material-evidence and whole-delivery scope prerequisites only
for that 5/5 adaptive verdict. It does not assert that excluded sources, generated
reconstruction or native CAD acceptance were verified. Preserve immutable packet
validation, live revision and reviewer identity, actual P1/P2 findings, CI, native
acceptance and merge-queue gates. Other verdicts and full-source mode retain their
existing requirements.

## Complete coding and quality standards

The previous repository standards are incorporated into this skill **in full**,
including every formatting rule, naming constraint, example, architecture rule,
CAD requirement, frontend/design instruction, and supporting resource. They are
active instructions, not a shortened summary or an archive to ignore. There is
still exactly one discoverable repository skill.

Read [the complete standards index](references/Standards/Index.md) at the start
of repository work, including its explicit conflict precedence and resource-path
mapping. Read every applicable document below before changing its area. Each
portable document includes the entire former skill; original steering versions
and interface resources remain accessible from the index. The manifest records
all 102 original files at the pinned pre-change commit. Remote CI verifies the
historical inventory and bytes. The readable
standards omit retired file-notice policy and apply the explicit branding edits
recorded in the manifest; unrelated rules remain intact.

| Work                                              | Required complete standards under `references/Standards/`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every code or related text change                 | [Code formatting](references/Standards/Portable/CodeFormatting.md), [complete implementations](references/Standards/Portable/NoStubs.md), [naming](references/Standards/Portable/NamingConvention.md), [identifier markers](references/Standards/Portable/IdentifierMarkers.md), [declaration splitting](references/Standards/Portable/SplitLargeDefinitions.md), [repository structure and security quality](references/Standards/Portable/RepositoryStructure.md)                                                                                                     |
| Declarations and code documentation               | [Mandatory rationale-comment policy](references/Standards/Portable/RationaleComments.md), covering every existing Python declaration lambda and module binding                                                                                                                                                                                                                                                                                                                                                                                                          |
| Git operations, shared state, or agent work       | [Main protection](references/Standards/Portable/GitNeverTouchMain.md), [user-owned workspace](references/Standards/Portable/UserOwnedWorkspace.md), [worktree isolation](references/Standards/Portable/IsolatedAgentWorktrees.md), with this skill's normal-PR and administrator merge rules                                                                                                                                                                                                                                                                            |
| Errors or failures                                | [Complete repair](references/Standards/Portable/FixErrorsDontAsk.md), plus this skill's CI/review follow-up                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Python dependencies or Python CI                  | [Python package manager](references/Standards/Portable/PythonPackageManager.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| Actions or runner changes                         | [Immutable dependency and runner pins](references/Standards/Portable/PinDependencies.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Pixi manifests                                    | [Pixi lockfiles](references/Standards/Portable/PixiLockfiles.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| MCP tooling and its documentation                 | [Compact tool descriptions](references/Standards/Portable/CompactToolDescriptions.md), [MCP tool documentation](references/Standards/Portable/McpToolDocPages.md)                                                                                                                                                                                                                                                                                                                                                                                                       |
| CAD parsing, writing, conversion, or verification | [CAD success criteria](../../../Documentation/Reference/Operations/CadSuccessCriteria.md) (mandatory), [no CAD runtime](references/Standards/Portable/NoCadRuntime.md), [no donor blocks](references/Standards/Portable/NoDonorBlocks.md), [lossless translation](references/Standards/Portable/LosslessTranslation.md), [complete implementations](references/Standards/Portable/NoStubs.md)                                                                                                                                                                           |
| Reverse engineering a CAD format or CAD binary    | [CAD success criteria](../../../Documentation/Reference/Operations/CadSuccessCriteria.md) and the complete [reverse-engineering instruction book](../../../re/Playbook/README.md), read before starting                                                                                                                                                                                                                                                                                                                                                                 |
| React, frontend, UI, pages, styles, or layouts    | [Frontend stack](references/Standards/Portable/FrontendStack.md), [component architecture](references/Standards/Portable/ComponentArchitecture.md), [design-system discipline](references/Standards/Portable/DesignSystemDiscipline.md), [layout](references/Standards/Portable/LayoutSystem.md), [scope](references/Standards/Portable/NoUnrequestedStyling.md), [React Doctor](references/Standards/Portable/ReactDoctor.md), [shadcn composition](references/Standards/Portable/ShadcnPages.md), and the complete applicable interface/design documents in the index |
| Public page metadata                              | [Page-title separator](references/Standards/Portable/PageTitleSeparator.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| HostControl services and contracts                | [HostControl contract](references/Standards/Portable/HostcontrolContract.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| WorkOS backend authentication                     | [WorkOS token verification](references/Standards/Portable/WorkosTokenVerification.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Work requiring Linear tracking                    | [Linear issue tracking](references/Standards/Portable/LinearIssueTracking.md), within the user's authorized scope                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| User-facing responses                             | [Chat style](references/Standards/Portable/Chats.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |

Current user instructions and this skill's explicit precedence govern local
verification and review timing. Unit tests are prohibited. Mandatory rationale
comments, review through the configured reviewers, administrator-only merge
authorization, and the `re/` exemption continue to apply.

## Act immediately in Codex and Claude Code

**Models need to just do things.** In both Codex and Claude Code, treat an authorized request as an instruction to execute now. Begin the necessary tool work in the same turn, make routine implementation decisions, and carry the change through publication and follow-up. Do not substitute a plan, extended investigation, repeated reassurance, or an offer to continue for the requested action.

For a narrow fix, the initial path is: read the supplied failure, resolve repository identity and applicable instructions, use an isolated worktree, inspect the implicated source and its direct callers/tests, implement the coherent fix and regression coverage, inspect the scoped diff, commit, push, and open the PR. Start editing once those inputs establish the change. Do not keep researching after the next implementation step is clear.

Keep pre-publication investigation limited to facts that can change the implementation, authorization, or publication destination. Use one targeted memory lookup when required; do not read historical rollouts, inventory unrelated tools or services, explore unrelated repository history, or repeatedly read instructions without a concrete dependency. Consult the relevant official documentation for the specific API behavior being changed; avoid broad documentation searches and speculative failure catalogues. Start CI after opening the PR, follow the review timing below, and inspect detailed merge requirements. Required safeguards remain required; perform them once rather than using them to justify repeated discovery.

Prefer a complete, reviewable first implementation over optional refinement. If investigation is expanding, identify the exact unanswered question and make the next action resolve it. If the evidence already supports implementation, stop investigating and edit. If a missing fact truly prevents a correct fix, report that specific blocker promptly while completing independent authorized work. Never fill missing evidence with an invented cause or publish a knowingly incomplete change as a completed fix.

**An urgent instruction such as "open the PR now" changes the immediate priority.** Publish the prepared coherent change using only the remaining necessary scope and authorization checks; defer optional exploration and polish. Do not respond with another investigation plan. If publication is impossible, immediately state the concrete blocker and completed work. Do not claim that a PR exists until GitHub returns its number and URL.

**Immediately after PR creation, tell the user its number and clickable URL before further tool work.** Then attach it where supported and start the CI, review, and conflict checks below. Do not withhold the number while checking CI, attaching artifacts, inspecting review results, or preparing a handoff. Report blockers and material scope limitations when they become known, not only in the final response.

An observability change is not proof that a production failure is repaired. If the original rejection reason or live verification is unavailable, disclose that limit immediately and label any necessary diagnostic PR accurately. Do not present restored diagnostics, a speculative workaround, or green CI as a verified root-cause fix. Keep the original objective open until its actual completion conditions are met or a concrete blocker is reported.

## Time-sensitive delivery

**Getting the PR open and ready to merge is time-sensitive.** Prioritize the shortest safe path to a complete, scoped implementation and initial publication so remote CI can start promptly. Follow the review timing below. Defer optional exploration, unrelated cleanup, and repeated non-test validation that has already passed without relevant changes. Do not delay publication for local tests.

Start CI and mergeability checks immediately after publication. Start review at the time specified below. Inspect results for active gates as they arrive, use waiting time for independent authorized work, and publish coherent fixes promptly.

Urgency preserves the existing scope, authorization boundaries, and completion gates. Require fresh passing CI, a clean review from every configured reviewer, and satisfied merge requirements before claiming the PR is ready to merge.

## Invocation and scope

Agents must use [the agent planning workflow](../../../Documentation/Planning/AgentWorkflow.md)
to select scheduled work, claim it, update state and hand it off.

Before selecting, claiming or dispatching work, follow
[repository planning](../../../Documentation/Planning/README.md) and the root
`AGENTS.md` planning rules. Refresh the live scope claim, schedule, prerequisites,
delivery PR and resource ownership. Preserve existing task owners. Update the owning
register, explicit planning links and organization project when scope, ownership,
blockers, schedules, PRs or acceptance evidence change. Regenerate and check planning
views with `uv run --locked python re/automation/Planning/Build.py` and `--check`.
Keep qualification stages and exact revision evidence separate. A project assignment,
scheduled forecast or generated prompt never proves readiness or starts a runtime.

In Claude Code, ask `use standard-pr-practice to <requested change>` in a normal message; `CLAUDE.md` routes to this file. No native Claude slash command is installed. In Codex, use `$standard-pr-practice <requested change>`, including within a `/goal` prompt.

A direct invocation with a request to implement a change and open its PR explicitly authorizes the necessary scoped implementation and CI execution repairs, conventional commits, normal pushes to that PR's head, PR creation, justified CI reruns, each exact review trigger loaded from `ReviewBot.json` and evidence-backed finding replies, and resolution of genuinely addressed review threads from every configured reviewer. Implementation, PR publication, skill invocation, author permissions, and green CI do not authorize merging. Only an explicit merge request from a verified repository-policy administrator defined below or a user with verified current base-repository `admin` permission authorizes the agent to enroll this task's PR in the merge queue, enable auto-merge, or merge it. A request from anyone outside those administrator categories cannot supply this authorization. Verify the requesting user's GitHub identity rather than assuming that the authenticated tool account is that user. An administrator's explicit request to merge when ready remains valid through ordinary repairs; do not request duplicate permission. Activation, quoting, or inspection alone authorizes no repository publication. Editing the skill follows the same authorized repository-change workflow as other edits. Automatic selection does not supply otherwise missing implementation or publication authorization. Honor narrower user instructions such as "leave uncommitted", "do not push", "do not comment", or "leave the PR open"; complete permitted work before reporting the remaining boundary.

Work only on the requested change and its PR, including coherent root-cause repairs needed to satisfy this PR's CI, review, and conflict gates. Do not repair main, reuse another task's PR, silently retarget a PR, or add unrelated feature work. Continue the PR already created by this task instead of opening duplicates. If the user explicitly requests an existing PR, resolve that target before making changes.

Never force-push, rewrite published history, push directly to the base branch, close an unmerged PR, remove or reorder a merge-queue entry, dismiss a blocking review, change repository settings, install any reviewer, publish releases, or message humans unless the user separately authorizes that action. Merge only this task's verified ready PR after explicit authorization from a verified repository administrator; the same authorization is required for queue enrollment or auto-merge. Respect enforced tool approvals and branch protections. Scoped review requests and replies to each configured reviewer's findings are the only messaging authorized by this workflow.

## Administrator-requested merges

`jdharcourt` and `odinglynn` are repository-policy administrators with merge privileges. Either may explicitly authorize an agent to merge, enroll in the queue, or enable auto-merge. Verify the requesting user's GitHub identity. Other administrators require current base-repository `admin` permission verified through the collaborator-permission endpoint. Tool-account access alone does not establish the requester's identity or authority.

This policy designation grants workflow authorization, not GitHub platform permissions. On 2026-11-26, GitHub reported `jdharcourt` with the `write` role and `admin: false`. Do not describe this designation as a GitHub admin grant. All current-head CI, configured review, merge-queue acceptance, enforced protections, and tool approvals still apply. Supported overrides require actual platform capability and the existing explicit merge authorization.

When a verified repository administrator asks an agent to merge a PR, that request authorizes the agent to merge once all applicable CI is green on the current revision and the PR is conflict-free. Verify administrator permission and merge readiness, address actionable review findings, and use the requested merge method. An administrator's merge request also authorizes the supported admin override (such as `gh pr merge --admin`) when branch protection otherwise blocks the merge; do not ask for duplicate permission. This does not authorize merging failing, pending, or conflicting PRs, changing repository protection settings, or bypassing enforced tool approvals. Report unavailable automated review evidence separately from independently enforced merge requirements.

## Always use an isolated worktree for coding

**ALWAYS USE AN ISOLATED WORKTREE FOR ANY CODING WORK, unless the user explicitly instructs otherwise.** This applies before implementation and throughout CI fixes, review fixes, conflict resolution, dependency updates, generation, and validation. It is not conditional on whether the primary checkout is dirty. Non-coding work that does not need a repository worktree, such as writing prose or creating a personal local skill, is exempt.

Read repository identity and applicable instructions from the original checkout as needed, then perform the coding work in a dedicated isolated worktree. Reuse only a suitable worktree already owned by this task. Otherwise create one from the freshly fetched intended base, normally the remote default branch, with a unique `codex/` branch unless the user specifies another name. For an explicitly targeted existing PR, start from its verified remote head. Keep an explicit record of the worktree path and push destination.

Preserve unrelated files, staged changes, unpublished commits, and interrupted Git operations. Do not stash, reset, discard, stage, commit, or publish another task's work. Do not abort an existing operation to obtain a clean checkout. An unrelated interrupted merge/rebase/cherry-pick stays in its original worktree.

## Kit merge queue

Read [../../../MergeQueue.md](../../../MergeQueue.md) for the checked-in queue configuration and activation sequence. PR checks cover jobs measured below 45 seconds and also run Pyright, Mypy and Python steering. Jobs at or above 45 seconds run in the merge queue. On 2026-12-02 the owner explicitly authorized the conversion contract compatibility preflight as a permanent PR-phase exception even if complete hosted duration exceeds that threshold; its cases still run in complete candidate acceptance. The phase allocation and measured durations are documented in `MergeQueue.md`. The `Merge queue acceptance` check records deferral on pull requests and fails closed on merge groups unless every acceptance and heavy security job succeeds. A green PR is eligible for enrollment, not proof that acceptance passed. Do not wait for deferred heavy jobs before authorized enrollment, and never bypass them to merge.

Add specialised end-to-end and compatibility tests to the complete suite under `tests/`. Run them through the existing merge-queue planner, shards, and completeness report. Fusion, CLI, and new specialised coverage share this workflow and its runners. Keep required preparation in the shared queue jobs. Use this execution path for new specialised tests.

Use each configured reviewer's own review and status indicator; do not add a duplicate approval workflow or CI check. Reviewer approval remains separate from CI health. No human or code-owner approval is required. Keep automated review out of `Pull Request / CI Agg`, its allowlisted workflows, and PR CI evidence reuse. Register every PR and merge-queue CI job in the [CI allowlist](../../../.github/scripts/CiAllowlist.cjs) for its applicable phase. See [MergeQueue.md](../../../MergeQueue.md). Queue aggregation includes every heavy workflow check and requires acceptance to complete successfully. Acceptance does not wait on the aggregate. Changing the configuration does not install integrations or change repository protections; `Reviewers` defines native review evidence. Report independently enforced requirements separately. Its normal PR reporter uses the trusted default branch through `pull_request_target`. Pyright, Mypy and Python steering are required in both phases. Other validation jobs retain their assigned phase. Light change-range checks run on PRs under the requested 45-second policy. Security scans and test planning run on the merge-group candidate. The rollout preserves the former job set until its version marker reaches the trusted base. The separate GitHub-managed Code Quality service requires an administrator to disable its PR scans in repository settings. A test module reuses a passing result only from an accepted ancestor candidate when every file and folder that it recorded is unchanged; every other test runs on the candidate. Follow [references/ReviewFindings.md](references/ReviewFindings.md) for verified reviewer identity and current-head review evidence.

The repository-root `re/` workspace remains exempt from code standards and unit-test requirements. Git isolation and preservation of user-owned work still apply. Prefer Python for backend work and React for frontend work. Preserve the repository MIT notices. New skill frontmatter uses `license: MIT`.

Do not stage, commit, or distribute proprietary vendor software, including
SOLIDWORKS DLLs, interop assemblies, executables, installers, SDK code, symbols,
license files, or decompiled vendor listings. Renamed and compressed copies are
also prohibited. Keep licensed software outside repository checkouts. CAD files,
documents, independently authored tools, and recorded format knowledge remain
permitted. The research exemption does not waive this restriction. Read the
[research artifact policy](../../../Documentation/Reference/Research/ResearchArtifacts.md)
before adding research inputs. Never force-add an ignored vendor artifact.

## Maintained documentation

Use [the documentation writing rules](../../../Documentation/Standards/WritingRules.md)
for maintained prose. Follow the [information plan](../../../Documentation/Maintenance/InformationPlan.md)
and [review procedure](../../../Documentation/Maintenance/Review.md) when adding or changing
user information. Record the exact standards editions and evidence gaps through
[the conformance matrix](../../../Documentation/Standards/Conformance.md).
Do not claim complete ASD-STE100 or ISO/IEC/IEEE 2651x conformance from sentence
length, formatting, public abstracts, or green CI alone. Preserve the byte-exact
historical standards payloads and legal notices.

## Large pull requests

Apply this workflow when the user identifies a change as large or the
[repository size workflow](../../../.github/workflows/PullRequestSize.yml)
classifies it as `HIGH` or `EXTREME`.

- Run relevant local integration, compatibility, end-to-end, smoke, and
  repository policy tests with the repository's pinned tooling. This is
  standing authorization for local reproduction and debugging at those
  boundaries. Unit tests are prohibited. Verify every applicable PR CI and
  merge-queue check on its required remote revision.
- Delegate independent work to parallel agents with clear file ownership.
  Designate one owner for each shared vendor oracle or VM. Agents may use
  available exact-build symbols and format notes within the repository's
  research artifact policy.
- Retain needed evidence and close completed task-owned Hopper documents
  promptly. Coordinate use of the shared REA connection when applicable.
- Start CI as work proceeds and request review when work is nearly ready. After the full
  requested scope and its pre-review acceptance evidence are complete, require
  current-head review and follow up on every configuration entry and finding.
  Current-head approval and passing native reports remain required before
  readiness. Queue acceptance follows its normal enrollment gate.

## Local execution rules

Apply the large-PR authorization above and any explicit current user
authorization. For other work, run tests in remote CI. Inspect command scope
and use the pinned runtime. Heavy acceptance runs on merge-group candidates.
Report local, PR and queue evidence from their actual executions.

Read applicable `AGENTS.md`, `CLAUDE.md`, repository documentation, and the PR template. Follow the user's current instructions over conflicting defaults inherited from the source skills. For this user:

- Use conventional commits with concise lowercase imperative descriptions
- Always push with `--no-verify`, as explicitly directed by the user; do not disable hooks permanently or bypass enforced branch/tool protections
- Follow the local execution rules above and verify required remote acceptance and security checks on the merge-group candidate
- Unit tests are prohibited in Kit; preserve and extend integration, compatibility, end-to-end, smoke, and repository policy coverage at real boundaries
- Run applicable validation within the local execution rules with pinned tooling. Avoid optional or redundant checks that delay publication
- Add the mandatory rationale comment above every Python declaration, lambda, and module binding; do not add other explanatory comments or comment-oriented docstrings
- Keep chat lowercase, extremely concise, without emojis or terminal full stops; artifacts may use normal technical formatting

The `--no-verify` direction is specific authorization for the push flag, not permission to conceal failed checks or disable CI. Run required hooks and validation through the authorized local or remote path. Never claim unexecuted tests passed.

Use available first-party repository/GitHub tools when preferred by repository instructions, otherwise an authenticated `gh`. Every shell invocation of `gh` must contain only that command: no pipes, redirects, shell variables, command substitution, or chaining. Parse returned data separately. Read [references/GithubCommands.md](references/GithubCommands.md) for command and pagination mechanics. The workflow must also work in Claude Code without Codex-specific tools, memory, or subagents.

## 1. Implement and open the right PR

Resolve the actual repository root, remotes and Git host, default branch, intended base, working tree, index, and existing task artifacts before creating the isolated worktree. Never assume the current folder is a Git repository or that `origin` is the writable head repository. For forks, query the PR in the base repository and push only to the head repository.

Consult current official documentation before changing behavior that depends on a framework, SDK, service, library, or CLI. Implement the requested production behavior coherently, add integration or acceptance coverage at a real component or process boundary, and follow repository-specific changelog and PR-template requirements. A stub, mock success, type seam, reachable route, or unrelated passing check does not establish that the production flow works. For UI changes, render and inspect the changed state using the repository's preview requirements; report missing fixtures or credentials honestly.

Before initial publication, inspect the merge-base, the outgoing commit range, the three-dot diff against the freshly fetched intended base, its diff stat, and every changed path. Stage only task-owned files. A narrow PR must not inherit unrelated branch history. Perform applicable validation within the local execution rules, make a scoped conventional commit, push to the verified head with `--no-verify`, and read back the accepted SHA.

Open the PR with explicit base and head and a description of the final problem, behavior, and real validation evidence. Include required changelog declarations and links to new entries, or the repository's concrete exclusion reason. Use a structured body or an exact temporary body file; do not embed multiline text in a fragile shell command. Attach every created or explicitly targeted PR when the host supports task artifacts. Read back its number, URL, state, head repository/ref/SHA, base repository/ref/SHA, and mergeability; do not infer them from local branch names.

## 2. Start CI and schedule review

Opening the PR begins CI and mergeability follow-up for its observed head and base. It does not start model review.

When the bounded work is nearly ready, needs approval, or is being prepared for merge, request the configured reviewer with one complete `AccountReview.MentionCommands` entry as a new PR comment. Verify no request is already pending on that head. After material repairs, request again when ready. A fresh mention may reassess a neutral report once its blocker is resolved. CI does not restrict code approval; drafts and conflicts still do. All applicable CI must pass before queue enrollment or merge. Never invoke removed reviewer slash commands.

Follow [the review request procedure](references/ReviewFindings.md#request-review-for-the-current-head), verify the responding app and exact reviewed head, and address its blocking findings. Missing approval remains a readiness blocker.

Track a compact live record: target identity, accepted head SHA, current base SHA, applicable check/run/attempt IDs and URLs, the verified reviewer login or app identity, last observed review or trigger head, current result from every configured reviewer and its revision evidence, each finding and disposition, and mergeability/queue state. Refresh from GitHub whenever the head or base changes.

## 3. Diagnose, repair, publish, and repeat

Use the appropriate reference when a gate needs work:

- [references/Ci.md](references/Ci.md): inspect remote failures first, repair their causes, preserve all checks and acceptance gates, and verify every applicable check on the exact revision
- [references/ReviewFindings.md](references/ReviewFindings.md): read every finding from every configured reviewer, fix the substance, answer false positives with evidence, and require a completed current-head review with every actionable finding addressed
- [references/MergeConflicts.md](references/MergeConflicts.md): verify conflicts before merging, preserve both sides' behavior and history, and verify the fresh remote head/base pair

For each code repair, consult necessary documentation, edit in the isolated worktree, add justified coverage, validate within the local execution rules, and review the staged paths and outgoing history. Refetch head and base before publishing. Integrate concurrent remote work safely, repeat affected validation within the local execution rules, commit conventionally, and push with `--no-verify`. Read back the accepted remote SHA, request review when due as described in [ReviewFindings.md](references/ReviewFindings.md), and re-inventory every gate.

CI follow-up includes the workflow, reusable workflow, action/script, runner sizing, caching, scheduling, sharding, concurrency, dependency-setup, and preview-harness changes needed to repair an evidenced failure on this PR. Do not request separate authorization just because the root cause is CI configuration. Preserve all applicable check names, test cases, acceptance coverage, trust boundaries, and timing targets. Use remote job/step timing to choose bounded scheduling or execution improvements and verify the full current-head suite afterward; account for runner cost when increasing resources.

Acceptance criteria remain fixed unless the user explicitly changes them. Any explicitly agreed timing budget includes scheduling, setup, execution, and finalization; do not invent a suite target, reset the clock, exclude slow jobs, skip checks, or relax that budget to obtain green. Kit uses the documented job timeouts and 90-minute queue response timeout; these are failure limits, not measured performance targets. Do not weaken assertions, delete failing tests, loosen coverage/lint/type/security gates, add suppressions or skip paths, mask failures, update baselines merely to accept defects, silence any configured reviewer, fabricate statuses, or alter repository protections. Trigger, condition, permission, path-filter, package-script, and task-graph changes must preserve every applicable validation and existing trust boundary. Interpret specific managed Preview authorization within the named Preview scope and apply the local execution rules above. These rules apply to this skill and its supporting references.

The repository owner explicitly approved only the two line-scoped `dangerous-triggers` exceptions on `pull_request_target` and `issue_comment` in `.github/workflows/ReviewRequest.yml`. This metadata-only dispatcher must never check out PR code or read app or account secrets. It verifies live comment authorization and passes only PR or comment numbers to the protected default-branch reviewer. This exception does not authorize other suppressions, relaxed admission, or changes to CI, approval or merge-queue gates.

Poll or yield in responsive intervals around 30–60 seconds, with brief updates only for material progress or blockers. Continue while evidence-backed repairs are progressing; do not impose an arbitrary fix-count limit or require another prompt. A watcher, timeout, successful push, stale approval, reaction emoji, neutral placeholder, or empty inventory never proves completion.

If either ref moves, invalidate stale evidence and inspect the new head/base pair. Head-dependent CI and every configured reviewer’s review must be fresh; merge-dependent CI and mergeability must match the new pair. Do not create an unnecessary base-merge commit if that pair is already conflict-free and no check requires it. If the PR closes, merges, is retargeted, or loses its head branch, report the target change and reassess before further publication.

## 4. Verify merge readiness from fresh remote evidence

Immediately before handoff, refresh PR identity, exact head/base SHAs, the full CI inventory, all outputs from every configured reviewer and threads, repository merge requirements, mergeability, and read-only auto-merge/queue state. Repeat if the candidate changes during verification. Require all of the following:

- Every expected applicable CI check has completed successfully for the current revision, including external and non-required CI; any legitimate skip/neutral is explained from unchanged conditional configuration
- Every entry in `Reviewers` has successful current-head native reports and an actual `APPROVED` review on the current head, with every reported finding either fixed or answered with concrete evidence; a comment, green reviewer check, stale approval, or human approval cannot substitute, and no invented score requirement is added
- All blocking P1 and P2 findings from every configured reviewer are fixed or answered with evidence, including top-level comments and outdated threads. P3 suggestions remain visible and advisory; separately enforced conversation-resolution requirements still apply. No blocking verdict is silently dismissed, and a green or neutral check alone cannot clear a blocking finding
- GitHub reports `MERGEABLE` or `mergeable: true` for the fresh head/base pair; `UNKNOWN`/`null` is pending, and `BLOCKED` is investigated for approvals/checks rather than assumed to mean conflicts
- Required approvals and repository merge requirements are satisfied before merging; before queue enrollment, every gate that can run outside the queue must pass, and applicable merge-group checks must pass before the queued PR merges

Green CI, a clean review from every configured reviewer, conflict-free state, required approvals, queue readiness, and a completed merge are distinct facts. Report each accurately. Once the pre-enrollment gates pass, report the PR ready for administrator-authorized queue enrollment. Without an explicit merge request from a verified repository administrator, leave the PR open and do not enroll it or enable auto-merge. With that authorization, enroll through the native queue and follow every merge-group gate to completion. The administrator-requested merge exception does not permit bypassing the queue's acceptance gate or independently enforced tool approvals.

Stop after verified PR readiness when no administrator has requested a merge, after verified authorized merge, at a user-imposed boundary or cancellation, or on a concrete blocker such as missing credentials, inaccessible evidence, required external approval, unavailable review from any configured reviewer after review is due, persistent service failure, a protected/refused push, or a repair requiring an unauthorized gate change. For an evidenced transient CI failure, allow one justified rerun; recurrence without new evidence is a blocker. Repeated findings from any configured reviewer with no substantive progress across roughly five complete iterations require a precise stalled-review report, not endless comments or declaring success. Continue independent repairs while a blocker leaves useful authorized work available.

## 5. Merge only with verified administrator authorization

First verify an explicit merge request from the identified repository administrator. Without it, leave the PR open. Refresh the exact head/base pair and every readiness gate immediately before the merge action. Use the user's requested merge method when provided; otherwise use the repository's supported default. Pin the operation to the verified head SHA using the first-party merge tool's expected SHA, the REST API's `sha`, or `gh pr merge --match-head-commit`. A changed head or base invalidates the relevant evidence and returns the task to verification. Read [references/GithubCommands.md](references/GithubCommands.md#merge-the-ready-pr) for command mechanics.

When the repository requires a merge queue, verify that its configured gates prevent merging while any applicable merge-group CI is pending or failing, including non-required checks. If the queue cannot enforce that existing all-CI gate, report the gap rather than enrolling or changing repository settings. Otherwise enroll the ready PR through its supported path and keep following its merge-group checks and queue state until it merges or a concrete blocker appears. Do not bypass the queue, enable auto-merge while pre-enrollment checks or review are pending, or treat enrollment as completion. If the queue changes the candidate or reports a failure, refresh the relevant evidence and repair actionable failures before proceeding.

Read back GitHub's merged state, merge commit SHA, and destination base branch. A successful request, enabled auto-merge, or queue entry alone does not prove a merge. A rejected merge is a blocker to inspect, never permission to weaken a gate or use an admin override without the authorization above. Merge evidence does not establish deployment.

Finish with a concise PR link, verified short merge SHA when merged, and the merged result or the exact remaining blocker with its evidence and smallest needed action. For an open PR, report the verified head SHA, pre-enrollment readiness, and deferred merge-group acceptance instead. Distinguish pending or unavailable evidence from failed code. For an open-PR request, completion means verified pre-enrollment readiness with queue acceptance explicitly deferred. Do not claim acceptance passed before the current merge-group candidate has passed, or mark an authorized merge complete while its gates remain unresolved.

The repository administrator explicitly authorized dependency-only CodeQL quality
classification on 2026-12-01. The nine quality rules recorded in
`tools/Security/Codeql/Classify.py` may be advisory only for exclusively mapped
locked dependency spans in the exactly rebuilt planning bundle. Retain all
security findings and first-party findings as blocking, keep unknown or stale
provenance blocking, and retain original SARIF plus classification receipts.
This exception does not authorize query exclusions or suppressed native alerts.
