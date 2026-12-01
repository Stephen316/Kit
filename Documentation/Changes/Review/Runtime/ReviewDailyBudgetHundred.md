# Shared daily review allowance

`AccountReview.DailyBudgetCents` is 10000 ($100 per UTC day). The shared
ledger counts spending plus live reservations across parallel workers. The
$1.20 per-review cap, scoped execution and budget notifications remain active.
The repository administrator explicitly authorized this increase on 1 December
2026. AGENTS.md and the canonical repository skill record the same allowance.
Existing spending is retained; this change adds daily capacity without resetting
the ledger. The trusted default branch supplies the limit after merge.

Verification: registry parsing confirms 10000 daily cents and 120 run cents.
Hosted admission, configured approval and native queue acceptance remain pending.
