# Recover frozen blind owner requests

`BlindRestart.Discover` reads a dedicated `Frozen.json`, validates its original
source pins, reconstructs the exact role requests and checks any owner claims
against the fixed dispatch ledger, admissions and completed report pins. It does
not choose new cases, charge calls or start capture. Missing freezes with existing
work, changed requests and claims without charges are rejected. An interrupted
charge remains held. A zero-budget profile stays inactive while preserving any
previously fixed positive allowance.

Offline verification recovered the original frozen plan from the recorded
2026-12-17 challenge exactly, rejected a missing freeze with a ledger, and held a
simulated partial owner claim while retaining its fixed allowance. The owner was
not invoked.
