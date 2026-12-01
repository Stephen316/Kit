# Configure account authenticated review

## Purpose

`AccountReview.ExecutionSeconds` sets the model execution deadline separately
from the reporting target and spending caps. See
[review execution deadline](../Changes/Review/Runtime/ReviewExecutionDeadline.md).

Run automated reviews on GitHub-hosted runners without an always-on server.
The [free Cloudflare webhook](../Changes/Review/CloudflareAccountReviewer.md) acknowledges signed authorized mentions and dispatches the same protected runtime.
GitHub Container Registry can store the public digest-pinned runtime image; standard GitHub runners execute it.
No free reserved runner capacity or fixed startup latency is available.
The GitHub App posts findings, a five-point soundness score, a native check, and a revision-bound review.
The workflow never merges a PR or enrolls it in the merge queue.
A metadata-only dispatcher requests review only after an authorized mention on an open PR.
Opening, pushing, editing, ready-for-review events, and scheduled scans do not start model review.
The legacy Actions dispatcher retains its owner-approved comment-trigger exception and never checks out PR code or reads private credentials.
The Cloudflare dispatcher uses encrypted app credentials after signature validation and never receives account authentication.
Review runs even when CI fails, the PR is a draft, or its branches conflict.
Agents post the configured mention when work is nearly ready, needs approval, or is being prepared for merge.
Approval remains a separate, stricter decision.

## Before you start

You need organization owner access, a dedicated Codex login, and a GitHub App installed on Kit.
Keep public PR creation restricted to collaborators.
OpenAI advises against account-authenticated automation for public repositories, including this repository.
The repository owner explicitly selected this authentication method despite that warning.
Isolation reduces exposure but does not establish a risk-free setup.

Read [the account authentication guidance](https://learn.chatgpt.com/docs/auth/ci-cd-auth).
Do not reuse the CI session on another machine after seeding it.
Do not place account credentials in chat, source control, artifacts, or logs.

## Register the app

1. Open [TryUniCAD app registration](https://github.com/organizations/TryUniCAD/settings/apps/new).
2. Choose a unique app name and use the Kit repository URL as its homepage.
3. Keep user authorization disabled; configure signed webhooks when deploying the free acknowledgement Worker.
4. Limit app installation to the owning organization.
5. Set these repository permissions.

| Permission    | Access | Purpose                                                  |
| ------------- | ------ | -------------------------------------------------------- |
| Pull requests | Write  | Publish approving or change-requesting reviews           |
| Checks        | Write  | Publish the app's own review report                      |
| Actions       | Write  | Dispatch the protected reviewer and verify CI evidence   |
| Contents      | Write  | Make app approvals eligible for required-review counting |
| Environments  | Write  | Persist the refreshed CI login as an environment secret  |
| Issues        | Write  | React to an admitted PR comment as the installed app     |

6. Register the app and install it on Kit only.
7. Generate a private key and store it outside repository checkouts.
8. Set repository variable `REVIEW_APP_ID` to the numeric app ID.
9. Store the key in environment secret `REVIEW_APP_PRIVATE_KEY` under `AccountReview`.

The Actions approval checkbox controls `GITHUB_TOKEN` and is not required for this app.
The app tokens are restricted separately for credential persistence and review publication.
The model container receives neither token nor the app private key.
The app installation needs contents-write access for required-review eligibility.
The publisher token retains contents-read access; GitHub evaluates the installed app permission for approval counting.
Contents-write access permits code pushes, although the reviewer performs no code push.
Accept the installation permission update after saving app permissions.
Verify native approval and GitHub eligibility separately.
See [the observed approval permission behavior](../Gotchas/Review/Runtime/ReadOnlyAppApproval.md).

## Seed account authentication

1. Create a dedicated temporary Codex home outside the checkout.
2. Sign in with file-backed credential storage.

```sh
mkdir -m 700 /private/tmp/KitReviewLogin
CODEX_HOME=/private/tmp/KitReviewLogin codex -c 'cli_auth_credentials_store="file"' login
```

3. Create the `AccountReview` repository environment.
4. Restrict environment deployments to the protected default branch.
5. Store that login's `auth.json` as environment secret `CODEX_AUTH_JSON`.
6. Do not configure manual environment approval if unattended reviews are required.

Use a private secret channel or GitHub's secret interface for credential transfer.
The runner writes rotated credentials back after the model process exits.
Environment secrets load when their job starts, so serialized account jobs receive the latest token bundle.
The account job queues up to 100 requests per slot and never intentionally cancels an active credential refresh.
`ACCOUNT_REVIEW_CAPACITY` defaults to one and accepts values from one through fifteen.
The admission job distributes workflow run numbers round robin across that many independent streams.
Each stream queues separately; this is bounded distribution, not a work-stealing scheduler.
Single-worker mode retains `CODEX_AUTH_JSON`; pooled mode uses `CODEX_AUTH_JSON_01` through `CODEX_AUTH_JSON_15`.
Slot one retains the original lock for rollout compatibility; the other slots have separate locks.
Create each credential through a separate login; copying one login into several slots is unsafe.
Persist each refreshed login only to its selected environment secret.
Raise capacity only after every enabled slot has its own validated login.
All sessions still share the account usage limits.
See [independent slot verification](../Changes/Review/Runtime/IndependentAccountSlots.md).
It retains the lock through native publication and rechecks existing reports after acquisition.
Queued reloads preserve [handled receipt reuse](../Changes/Review/QueuedReceiptReuse.md) while rechecking live comment authorization; initial admission still refuses handled requests.
Admission, source collection and progress reactions can run while another account job is active.

## Activate and verify

1. Resolve the app's actual app ID, bot account ID, and login from GitHub.
2. Replace the previous reviewer in `ReviewBot.json` with those verified identities and the app's native check name.
3. Configure mention-only review and agent requests near readiness, approval, or merge.
4. Set repository variable `ACCOUNT_REVIEW_ENABLED` to `true` only after the configuration is accepted.
5. Post a configured authorized mention on an open same-repository PR.
6. Verify dispatch starts without waiting for CI; CI is enforced independently before merge.
7. Verify the app's review identity, reviewed head and base, findings, score, and native report.

Post one complete `AccountReview.MentionCommands` entry from the registry as a new PR comment.
The commenter must have current write, maintain, or admin permission.
Agents request review when bounded work is nearly ready, needs approval, or is being prepared for merge.
Opening, pushing, editing, reopening, and ready-for-review transitions alone do not request it.
No scheduled scans or unsolicited PR discovery run.
After material repairs are ready, post a new mention to review the current head.
Code approval does not wait for CI. A pending or failed CI result still prevents merge readiness.
A retry through workflow dispatch requires input `comment` naming an authorized unhandled comment.
Bare PR numbers, `force`, and legacy CI run IDs no longer authorize execution.

Mentions inspect the live proposed head and target branch, including failed CI, drafts, and merge conflicts.
Quotes, longer comments, edited comments, bot comments, and ordinary issue comments are ignored.
The legacy Actions admission step runs without app or account credentials.
Cloudflare verifies the signature before minting a repository-scoped app token for live permission checks.
The app adds eyes after authorization and before source collection.
With the Cloudflare dispatcher enabled, acknowledgement precedes hosted-runner admission.
The legacy Actions fallback can delay acknowledgement until its runner starts.
A completed approval receives thumbs up, requested changes thumbs down, and a neutral review hooray.
Runtime or publication failure receives confused instead.
Each transition removes the app's previous lifecycle reactions.
Failure also publishes a failed native report with its workflow log link when a snapshot was selected.
If the whole workflow is cancelled or its completion job fails, the progress reaction can remain.
The model receives neither reaction token nor account publication credentials.
Both reaction tokens need Issues write and Pull requests write in this repository.

App-attributed, revision-bound receipts prevent duplicate execution for the same handled comment and head.
A new commit invalidates stale approval but does not request another model review.
Post a fresh mention when that revision is ready.
Reactions and review comments are not substitutes for actual approval.
The workflow and scripts must be deployed on the protected default branch before mention-only behavior is live.
Registration, installation, configuration, activation, and implementation publication remain separate facts.

## Approval policy

Approval requires complete source coverage, a complete scope-matching review, a score of at least four, and no unresolved P1 or P2 findings.
P3 suggestions remain advisory and can accompany approval.
Blocking findings need concrete evidence of a defect, regression, security exposure, or unsupported claim.
Optional polish and unrelated unfinished parent work do not block a sound bounded delivery.
Incomplete coverage or a score below four leaves a neutral review without approval; actual P1 or P2 defects request changes.
Findings on valid diff lines appear as [native code conversations](../Changes/Review/InlineReviewFindings.md), with GitHub code context and conversation resolution.
Other findings remain in the summary with source links.
It also requires a non-draft mergeable PR and matching current head and live target revisions.
CI is independent of code approval; completed successful CI and native queue acceptance remain required for merge.
The score alone never authorizes approval.
Reviews use a [verdict-first presentation](../Changes/Review/ReviewPresentation.md) with priority-grouped findings and collapsible verification details; presentation never changes the approval decision.
Malformed output, fork PRs, changed revisions, and unauthorized requests stop publication.
CI failure permits code approval; drafts and conflicts permit review publication but forbid approval.
GitHub must report the PR as mergeable.
The approval publisher no longer selects or verifies CI aggregate receipts.
The merge workflow still requires every applicable CI check and native queue acceptance.
An old `base.sha` in PR metadata does not establish the current target branch revision.
Production input uses a [complete immutable source bundle](../Changes/Review/Context/CompleteReviewInputs.md), with every changed path and complete before, after and target identities.
The restricted source reader provides full paged text/binary reads, literal searches and dependency discovery without shell, network or arbitrary host-file access. The pinned client discovers and calls these tools directly; code mode is disabled.
The host verifies required read coverage before accepting a complete verdict. Verified immutable blob caches avoid repeated collection; they never reuse approvals or model conclusions.
Generated planning views can instead carry exact reconstruction receipts under the [strict generated coverage requirements](../Changes/Review/GeneratedPlanningCoverage.md). All nineteen explicit generator outputs are eligible when the unchanged trusted generator reproduces both revisions from fully supplied changed inputs; a generated filename or cached hash alone never establishes coverage.
This requires an unchanged trusted generator, unchanged other dependencies, fully supplied supported input changes, matching before and after bytes, and a current trusted base.
Failed or unsupported reconstruction retains partial coverage and never authorizes approval.
The available source can still receive a partial review, but the trusted publisher refuses approval whenever source coverage is incomplete.
The model must report incomplete review when surrounding context is insufficient.
Before-content comes from the merge base; target-content shows concurrent changes on the live target.
Project policy comes from the trusted workflow revision, so older stacked branches do not need to contain newer policy files.
`AccountReview.RequestProtocol` coordinates dispatcher rollout with the trusted handler.

Review is separate from native CAD acceptance, CI health, and merge authorization.
Existing merge-queue acceptance remains mandatory.
No model score guarantees that a change cannot introduce a defect.

## Review runtime

`AccountReview.Model`, `AccountReview.ReasoningEffort`, and `AccountReview.ServiceTier` in the reviewer registry define the runtime for every review trigger.
The runner passes all three values explicitly to Codex instead of using CLI defaults.
The requested default is `gpt-6.1-terra` with `medium` reasoning and Standard (`default`) service.
The registry's 300-second target starts at the live mention timestamp and measures desired response time; exceeding it does not block execution or approval.
Queue and completion delays can exceed that target; free hosting cannot guarantee a successful review within five minutes.
Preparation and model execution share one protected runner job to avoid an additional runner allocation.
The model uses the trusted `AccountReview.ExecutionSeconds` safety limit, currently ten minutes, independently of queue time. Full-source mode permits at most one continuation. Adaptive mode uses one pre-sized, low-effort pass at the default service tier, with no source-browsing history or transport retries. The 120-cent hard spending limit remains separate. The combined job retains its fifty-minute platform limit.
The [context and usage limits](../Changes/Review/Runtime/BoundedReviewContext.md) retain immutable source evidence and the shared daily ledger. Current hard allowances are $1.20 per run and $100 per UTC day; the $0.20 target remains a goal. Adaptive execution fits its scope before spending, reserves final-answer capacity and publishes a completed outcome. A valid semantic verdict can approve; a spending interruption never invents one. Only the daily pool blocks admission for spending, with its existing deduplicated notification. [Current behavior](../Changes/Review/Runtime/BudgetSizedReview.md).
Unsupported model or reasoning settings fail the job without selecting another model.
The published review records the selected model and reasoning alongside its revision evidence.
The pinned image exports its Node binary's public certificate authorities to a PEM file and supplies it through `CODEX_CA_CERTIFICATE` and `SSL_CERT_FILE`.
This restores native-client TLS trust without disabling certificate verification or downloading another authority bundle.
The image runs as the non-root `node` user, and the workflow overrides it with the runner's own UID and GID.
The readonly container has a private `/run/kit-review` tmpfs as `HOME`, `TMPDIR` and its working directory, and has no writable shared temporary path.
It can also write to the `/auth` mount, which persists the rotated login, and the `/output` mount, which receives the report, and the `/coverage` mount, which records immutable source reads.
The `/sources` bundle and schema mounts remain read only.
The complete suite builds this image and runs it with the production isolation flags.

## If the task fails

If token refresh fails, reseed the environment secret using a new dedicated login.
If persistence fails, stop subsequent runs and reseed before retrying.
If the PR changed, request review for the new snapshot.
Refresh expired or stale CI evidence before merge; code review and approval can still run.
If the app identity is absent from the registry, complete verified configuration before activation.
Do not restore the previous reviewer as an automatic fallback.

## Current evidence

Implementation is under scope `AccountReviewer` in the [planning register](../Planning/Links.json).
App registration, bot identity verification, and reviewer replacement are recorded in this implementation.
The owner updated the app display name and organization logo.
The public app, installed app, bot account, and downloaded public avatar were verified after that change.
The configuration command refreshes mention commands from the verified app slug when an app is renamed.
Corrected permissions, protected environment secret storage, and a temporary read-only Kit installation token were verified during setup.
That token was revoked after verification.
At the owner's explicit request, initial seeding uses the existing local account session.
Local and CI refreshes can conflict; reseed CI if either copy can no longer refresh.
The [live deployment evidence](../Changes/Review/CloudflareLiveDeployment.md) records three completed hosted finding reviews and a clean native approval.
It also records native inline publication, reactions and credential persistence.
The public runtime image permits anonymous immutable downloads and contains no execution-time account or app credentials.
The clean fixture received an actual native approval with complete coverage and no findings.
A same-head draft reassessment dismissed that approval and published a neutral review.
Deployment and native queue acceptance of the superseded aggregate repair remain separate requirements.
Project synchronization is pending because this session's token lacks project scopes.

## Review materiality

The reviewer requires a supported failure path and practical impact for blocking findings.
Minor discrepancies and speculative concerns remain advisory.
Optional context and exhaustive edge-case proof do not alone make coverage incomplete.
Missing changed source, material contract evidence and mandatory acceptance obligations still prevent approval.
The minimum score remains four; complete coverage, scope, revisions and security gates remain enforced. CI remains an independent merge gate.

## Legacy bounded context CLI

The following limits apply to the retained offline compatibility collector, not production bundle preparation.

The restricted source reader supports 65,536-byte pages with a 98,304-byte encoded response ceiling and a matching runtime output allowance. [Larger source pages](../Changes/Review/Runtime/LargerSourcePages.md) reduce repeated model round trips while preserving exact coverage receipts.

The source collector keeps patches when the context fits. Before rejecting source snapshots for the 900,000-byte encoded budget, it removes duplicate patches for entries whose complete before and after text is retained. Proposed and live-target source text is unchanged. Partial or unavailable source keeps its omission status, and a context that still cannot fit remains incomplete or fails the final byte guard.

The inventory limit is now eighty files; the 160,000-byte per-source limit remains enforced. It does not qualify binary input, change generated-source verification or replace an actual approving review. [Change and verification](../Changes/Review/CompleteSourceBudget.md) · [Duplicate patch gotcha](../Gotchas/Review/RedundantPatchCapacity.md)

Final coverage metadata and generated receipts count toward the same encoded budget. The collector retries patch removal and explicit source omission after finalization, recomputing generated proof from remaining sources. On Windows, isolated proof processes provide their own writable temporary directory for SQLite. See [final coverage limits](../Gotchas/Review/FinalCoverageBudget.md) and [proof temporary files](../Gotchas/Review/IsolatedProofTemporaryFiles.md).

## Execution diagnostics

Download `Diagnostics.json` from the one-day `ReviewCoverage` artifact for model runs, including failed executions.
Inspect aggregate event counters across resumed attempts, usage, completed tool calls, process outcome, final-report availability and recorded source-delivery counts.
Unknown events and all payload text are excluded. No account credentials or raw execution streams are published.
A completed turn with a successful process distinguishes a normal final response from an observable turn failure or timeout.
It does not explain every model or service stopping decision.
Source-delivery counts remain separate from model assessment and the independent complete-coverage validator.
See [behavior and verification limits](../Changes/Review/Runtime/ExecutionDiagnostics.md) and [the successful-exit gotcha](../Gotchas/Review/Runtime/SuccessfulExitLosesDiagnostics.md).
Unfinished source assessment resumes in the exact session using [trusted unread ranges](../Changes/Review/Runtime/SourceAssessmentContinuation.md), with one shared runtime deadline and unchanged coverage and approval gates.

## Adaptive diff review

The trusted registry selects `ReviewMode: adaptive-diff` with a $1.20 per-run allowance and a $100 shared daily pool. Reviews vary depth within a risk-prioritized, budget-sized immutable diff packet. They can approve a sound completed scoped assessment without reading every whole file. Published coverage states selected-file counts and excerpt limitations; it does not certify excluded code or replace CI and native acceptance.

The scoped path uses one model assessment with source exploration disabled. Budget interruptions preserve a valid report and blocking findings. If no reliable semantic verdict exists, a completed nonapproving outcome is published instead of inventing approval. Authentication, provider, timeout and integrity errors remain explicit. [Behavior and verification](../Changes/Review/Runtime/BudgetSizedReview.md).

Adaptive review reserves separate spaces for diff excerpts, complete reconstructed planning inputs and referenced evidence. The $1.20 allowance includes a 30-cent final-answer reserve and client overhead. The complete prompt fits the remaining allowance and at most 830,000 encoded bytes; low-priority excerpts are removed first. Full planning snapshots retain their 512,000-byte allocation and references their 64,000-byte allocation, subject to the combined fit. Missing mandatory evidence is disclosed; it does not alone block a completed 5/5 changed-code approval. Context that cannot support an affordable semantic assessment finishes without a paid request. External links alone do not establish acceptance.

## Five-point changed-code approval

A completed 5/5 adaptive review without blocking findings approves its declared
changed-code scope even when context or evidence is omitted. Published limitations
remain explicit; code approval does not certify reconstruction, excluded source or
native acceptance. Integrity, live revision, identity, CI and queue gates remain.
See [changed-code approval](../Changes/Review/Runtime/ChangedCodeApproval.md).
