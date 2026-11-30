# Authorized review spending limits

The owner authorized up to $1 per review and $40 per UTC day across all review workers on 2026-11-30. This supersedes the earlier $0.25 per-review and $8 daily limits. The registry now sets `ReviewBudgetCents` to `100` and `DailyBudgetCents` to `4000`. The $0.20 target remains unchanged.

The existing serialized reservation and settlement ledger still counts shared spend and in-flight reservations. These are API-equivalent estimates, not a billing guarantee. No model, source-coverage, native approval, CI or queue acceptance requirement changes.

The limits become effective only when this registry revision is deployed on trusted main. Stopped reviews need a fresh authorized mention after deployment. Existing review and daily spending records remain intact.

Verification: both values satisfy the existing reservation boundary `1 <= review <= daily <= 10000`. Current-head PR CI and configured approval remain pending. The previous current-head approvals stopped at the old spending limit; a stopped or neutral review remains unapproved.

The bootstrap also carries the shared inherited security and integration repairs required for a native queue candidate: stdin/fixed paths for the legacy subprocess, exact public slot-name validation, the configured service-tier fixture, empty rejected-authentication output handling, and freshly generated planning outputs. These are the same bounded repairs carried by PRs 403, 404 and 405; no native CAD implementation is imported. [Repair evidence](../../Ci/NativeDispatchQueueSecurity.md).

Requested reviews now receive an attributable bot comment when the per-review or shared daily budget is reached. The comment states the reached limit, links the workflow usage evidence and explicitly withholds code approval. Retries of the same workflow attempt reuse the existing comment, verified against the configured bot identity. The daily-budget notification token gains only the pull-request write permission needed to publish that comment.

Parallel account execution and the serialized shared reservation/settlement ledger remain in place. The $1 per-review cap is hard; no advisory-limit or reservation-renewal behavior is introduced. Existing reservation process cases now exercise the authorized $1/$40 boundary, and new real-process notification cases cover both limits, retry deduplication and absence of approval publication through the complete queue suite. These cases are pending remote execution; they have not been claimed as locally passed.
