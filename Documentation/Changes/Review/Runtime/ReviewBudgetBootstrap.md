# Bootstrap the authorized review allowance

Increase the per-review API-equivalent allowance from $1.00 to $1.20. The shared daily cap remains $40 and parallel reservations continue to reserve the full per-review allowance. Full-source coverage, configured approval, blocking findings, revision identity, CI and native merge-queue requirements remain in force. This change does not implement adaptive review or guarantee that every review completes; PR #432 owns that separate delivery.

The existing process fixtures now cover a $1.20 reservation, admission of the final $1.20 daily slot, rejection of a competing reservation and idempotent settlement after a $0.10 result. Budget notifications use the configured $1.20 limit. These cases run through the existing complete merge-queue suite; they have not been executed locally.

PR #432 review run [46534963021](https://github.com/TryUniCAD/Kit/actions/runs/46534963021) used the trusted default branch's 100-cent registry and stopped at $1.007047400 without a completed verdict. This small configuration delivery allows a subsequent request to use the owner's already-authorized 120-cent allowance without bypassing review. Review and queue acceptance remain pending.

Task ReviewerBudgetBootstrap, owner jdharcourt, branch fix/review-budget-bootstrap-20261130. Native project synchronization remains pending because the token lacks read:project. Exit: configured exact-head approval and native queue acceptance establish the 120-cent registry on main; hosted review behavior remains separately measured.
