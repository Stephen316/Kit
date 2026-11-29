# Free webhook acknowledgement and hosted reviews

## Behavior

PR 410 adds a Cloudflare Worker for signed GitHub issue-comment webhooks.
The Worker accepts only a complete configured command from a currently authorized collaborator on an open same-repository PR.
It rechecks the comment, author, repository, installation, permissions and PR through GitHub before acknowledging and dispatching the protected default-branch review workflow.
An acknowledgement means review was queued, rather than that the model started.
Failed dispatch replaces progress with a failure reaction and returns a retryable response.
Workflow comment concurrency and native receipts deduplicate repeated deliveries.
An already-handled receipt is a completed request rather than a failed new publication.
Its completion reaction is read from the existing registered native review; no new approval is inferred.
Expiry still blocks new model work, while receipt reuse does not become a timeout failure.

Cloudflare holds the webhook secret and GitHub App signing key, but receives no Codex account authentication.
Codex executes on standard GitHub-hosted Linux runners using the protected account environment.
GitHub Container Registry stores the prebuilt image; it does not execute reviews.
No Cloudflare Containers, Durable Objects, paid Workers subscription or reserved runners are provisioned.
The existing GitHub dispatcher remains the fallback until repository variable `REVIEW_WEBHOOK_ENABLED` is `true`.

## Runtime and deadline

The canonical reviewer registry defines the model, medium reasoning, priority service tier and 300-second request budget.
The CLI receives the service tier explicitly, without a slower-model fallback.
Expiry starts at the live GitHub comment timestamp, including runner and account-serialization delays.
Expired requests cannot start model execution or publish approval.
Preparation preserves the selected revision before enforcing expiry so failures retain a native report.
Completed findings may publish after expiry with a non-approving verdict.
A non-approving reassessment withdraws the app's earlier approval through verified dismissal or a native change-request verdict; other reviewers are unaffected.
The model reserves time for graceful container shutdown, credential persistence and publication.
GitHub startup and completion jobs can still run after expiry; this cannot guarantee successful completion or final acknowledgement within five minutes.

The image workflow publishes the trusted default-branch runtime and records its digest in an immutable workflow artifact.
The reviewer checks that successful build, its repository and ancestry, and the exact Dockerfile and certificate-exporter hashes before reusing the digest.
Make the package public after its first publication.
Before bootstrap, after artifact expiry, or when the public image is unavailable, the reviewer retains its trusted image build.
An optional registry field `AccountReview.RuntimeImage` can explicitly pin a reported `ghcr.io/...@sha256:...` reference; an invalid explicit override fails.
A mutable tag never substitutes for the verified digest.
Free standard runners cannot be reserved or kept permanently warm for this workflow.

## Deployment

Create a fresh deployment directory with `python tools/ReviewCloudflare/BuildProject.py /private/tmp/KitReviewWebhookDeploy`.
It includes pinned tooling, Worker Python sources and the canonical public registry.
Run deployment tooling in that directory with Node 22.12 or newer and uv 0.13.4 or newer.
The staged configuration uses the ecosystem-required lowercase `wrangler.jsonc` filename.
Run `npm ci --ignore-scripts` before invoking `uv run --locked pywrangler deploy` so the local Wrangler version remains pinned.
The Worker initially has dispatch disabled.
Store `REVIEW_APP_PRIVATE_KEY` as PKCS8 PEM and `REVIEW_WEBHOOK_SECRET` through Wrangler secrets, never source or command arguments.
The account-scoped Cloudflare token needs Workers Scripts edit and Account Settings read.
Containers, DNS, zone and Codex account access are unnecessary.

The GitHub App needs Actions write for dispatch and must subscribe to **Issue comment**.
Configure its webhook URL to the deployed Worker's `/webhook` route with the matching secret.
After PR 410 reaches the protected default branch, enable `REVIEW_RUNTIME_ENABLED` on the Worker and `REVIEW_WEBHOOK_ENABLED` in the repository.
Verify signed delivery, acknowledgement, dispatch, review identity and current-head native approval separately.
Keep `ACCOUNT_REVIEW_ENABLED` as the protected account runtime's master switch.

Workers Free provides 100,000 requests per day with a CPU limit per invocation.
Exceeding the Free allowance rejects requests; this implementation never upgrades the plan.
Public-repository standard Actions compute and public GHCR image storage are free under GitHub's documented terms.
An existing paid subscription to another Cloudflare product is a separate billing fact.

## Verification

Cloudflare credential verification and account-plan reads succeeded without changing billing.
Real local workerd HTTPS smoke passed health, missing-signature rejection, signed ping, ignored events, disabled dispatch, malformed and oversized bodies, rate limiting and security headers.
The typed Worker repeated the core smoke checks successfully.
Local timing is not a measurement of live GitHub acknowledgement.
The actual deployment bundle also passed Wrangler dry run.
After the owner corrected Workers Scripts edit, the free deployment succeeded at `https://kit-review-webhook.jdharcourt123.workers.dev`.
[The deployment receipt](CloudflareWebhookEvidence.json) records the source hashes, disabled dispatch, and live health 200, unsigned-request 401 and signed-ping 200 checks.
The shared webhook secret was stored privately.
The owner enabled the app webhook and issue-comment subscription; the matching secret and verified HTTPS URL are configured.
The explicitly authorized app signing key is stored as a Worker secret.
A real local workerd probe signed a JWT and obtained an installation token before rejecting deliberately inadmissible repository metadata; it produced no reactions, workflow dispatch, model run or approval.
GitHub signed-ping delivery returned 200 in 0.49 seconds after shared-secret configuration.
Authorized issue-comment acknowledgement and dispatch, image publication and final end-to-end review timing remain pending.
The shared merge-queue suite owns production deployment and publication process scenarios.
No local Docker build is claimed because the Docker daemon is unavailable.

[GitHub-hosted run 46201049357](https://github.com/TryUniCAD/Kit/actions/runs/46201049357) took 260 seconds from the PR 409 command to completion.
Acknowledgement took 86 seconds and model execution took 18 seconds.
Those observations describe the prior deployment, rather than acceptance of this Worker.

`ReviewerCloudflare` and `ReviewerLatency` remain active in the planning register.
Native organization project synchronization is unavailable.

See the [dedicated login prerequisite](../../Gotchas/Review/AuthDirectoryCreation.md), [historical refresh recovery](../../Gotchas/Review/AccountRefreshFailure.md), [deployment access](../../Gotchas/Review/WorkerDeploymentAccess.md), and [client user-agent requirement](../../Gotchas/Review/WorkersClientUserAgent.md).

Pinned package-manager files and runtime-discovered SDK type modules use exact ecosystem names in the path-policy tables; neighboring files remain subject to normal naming checks.
See the [Worker redirect requirement](../../Gotchas/Review/WorkersRedirectMode.md) and [formatter path-segment repair](../../Gotchas/Ci/Formatting/BlackPathSegments.md).
See [approval withdrawal](../../Gotchas/Review/Publication/ReassessmentApprovals.md) and [deadline reporting](../../Gotchas/Review/Publication/DeadlineFindings.md) for publication limits and pending live acceptance.

The first current-head CI run identified a missing image-publication permission rationale and 31 previously excluded formatter inputs.
The workflow now explains its package write access, and the existing files were formatted with identical before/after syntax trees.
The complete audit for the implementation revision is [run 46205230781](https://github.com/TryUniCAD/Kit/actions/runs/46205230781); final acceptance remains pending.
