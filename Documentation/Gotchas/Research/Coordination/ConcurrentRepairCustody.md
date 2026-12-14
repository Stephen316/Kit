# Concurrent repair custody

Concurrent investigator admission can race a prior-charge import unless import and initial authorization share the same short ledger lock as reservations. Import validates the original digest and atomically publishes the exact original bytes before counting charges. A partial temporary file is not a reservation.

A proposal is reusable across worktrees, but its staging journal describes mutations in one owned worktree. Staging journals therefore live under a pinned worktree owner and retain an independent lock and receipt. Reusing the proposal does not reuse another worktree's staging proof.

Blocked queue results apply to the eligibility that produced them. An authorized call-budget increase changes queue eligibility while retaining the same cumulative repair scope; it admits only previously exhausted work. Unchanged eligibility still reuses its quarantined result.

The registered investigator process checks exercise concurrent admission, distinct staging owners and budget-sensitive queue restart. Their execution receipts remain separate from CAD acceptance.
