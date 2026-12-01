# Cache complete review context and enforce a shared budget

Reviews remain paused at the owner's request. Both review workflows are disabled,
`ACCOUNT_REVIEW_ENABLED` is false, and restart capacity is one. This repair does not
start a live model or re-enable reviews.

## Measured cause

[Retained hosted receipts](ReviewContextAudit.json) show 234,335 source bytes in
seventy reads for one review. Policies account for 166,815 bytes. Each text page was
also sent as base64, adding 312,596 redundant characters. Policy reads appeared
inside changing tool histories; sixty-four continuation attempts and fifteen
simultaneous workers amplified consumption. Historical token counters were discarded.
The exact historical Pro allowance consumed cannot be recovered.

## Complete context and caching

Text is delivered once as UTF-8; binary keeps exact base64. Pages permit 16 KiB
instead of 4 KiB. Every changed source remains available on demand. No new byte cap,
file-count cutoff or artificial omitted-source condition is introduced.

The trusted host validates and puts complete required policy text in a stable prompt
prefix before variable PR data. Digest-bound delivery receipts account for that exact
inline text. Changed source and all existing coverage, reconstruction, revision and
approval requirements remain mandatory. No model conclusion or approval is cached.
Identical prefix bytes make caching possible, but backend cache hits are not guaranteed;
actual cached counters are retained. The current account CLI uses session-derived cache
affinity, so a stable prefix alone is not proof of cross-review hits.

The registry keeps GPT-6.1 Terra with medium reasoning and selects Standard service
instead of priority. The model has a shared five-minute safety deadline and at most
one continuation, with its remaining allowance carried into that continuation.

## Account-wide spending controls

The owner selected a $0.20 target, $0.25 limit per review and one shared $8 daily
API-equivalent budget across all workers. `ReviewTargetCents`, `ReviewBudgetCents`
and `DailyBudgetCents` in the reviewer registry contain those values.

A serialized reservation job allocates from the single UTC-day ledger before any
worker starts its account model. The protected environment variable `ACCOUNT_REVIEW_SPENDING_LEDGER` holds
one shared state. Reservations are written and read back under the common GitHub
concurrency lock before a worker can start. Settlement uses that same lock and
replaces each reservation with verified observed usage exactly once. Numeric
`ReviewBudget` and `ReviewUsage` artifacts retain the audit trail. Unknown or interrupted work retains its full reservation; a verified skipped
model releases it. PR artifacts cannot alter this environment variable. Failed ledger reads or writes
prevent admission. The reservation lock is released before model
execution, so concurrent workers share the allowance rather than each receiving $8.
New work is deferred when observed spending plus outstanding reservations fills the pool.
The ledger starts with instrumented runs; earlier unmetered account use cannot be priced.

The pinned CLI's native rollout budget checks work at provider-response boundaries.
The host also monitors session token counters while the model is running and stops the
container at the per-review estimate. This catches costs before final verdict emission.
A request already in flight can overshoot a threshold; this is not a guaranteed exact
billing ceiling. No further continuation is allowed with unknown or exhausted usage.
Budget exhaustion is reported as a paused review, not omitted data or code approval.

## Measurement and reports

The base Standard-rate estimate is `(uncached input + 0.05 * cached input + 5 * output)
/ 1,000,000` USD using [official API pricing](https://developers.openai.com/api/docs/pricing).
Reasoning output is not added a second time. This is an API-equivalent estimate, not an
API charge or a percentage of Pro allowance. API cache-write and long-context premiums
are not inferable exactly from aggregate CLI counters. Native opaque budget units may
also differ from this estimate; the live host counter is an independent guard.

`ReviewUsage/Usage.json` retains numeric counters, cache use, timing, pricing estimates,
budget state and prefix identity for thirty days. Raw prompts, session text and credentials
are never uploaded as usage. Interrupted counters remain explicitly incomplete.
GitHub job summaries report cache usage and target/limit crossings. Native PR checks
report a per-review or shared daily budget pause without granting code approval.

## Verification and remaining acceptance

Existing candidate process coverage is extended for UTF-8 and binary fidelity, stable
full policy prefixes, complete source availability, live container stopping, safe usage
retention, a shared multi-worker ledger and rejection of invalid shared state.
Pinned-client compatibility uses a local simulated provider, not the account service.
Remote exact-revision checks and process execution remain pending. No live model was
started for this repair. Bot approval remains deliberately unavailable during the pause;
no review mention will be posted. Actual hosted cache savings require an explicitly
authorized bounded restart. Native project synchronization lacks project scopes.
