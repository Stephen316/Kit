# Qualify sealed conditional P04 controls

Call `QualifyCutPair` in the pinned verifier process with the proposal
path and SHA-256, capture configuration path and SHA-256, a read-only
exposure connection, and the expected SOLIDWORKS build.

The verifier replays the selected plans on both pinned checkouts.
It checks each exact owner claim, admission, native report, and original
native receipts. The two cases must have separate native processes and
remain disjoint from current exposure, peer claims, and cohort plans.

Each case must include independent blind-depth edits and its through-all
variant. The blind owner must agree with the exact native depth. The
through-all owner must show an absent depth. A conditional pass keeps
the frozen scalar rule held and does not publish a rule or change the
capture allowance.

## Offline verification

At revision `de1da5e9cd89b1af68bc305a22d4298a1375d756`, the retained
comparison checked `solidworks:0c7863d7642192a1` and
`solidworks:00216fede95ad71f` on SOLIDWORKS build `34.4.1`.
All 20 blind and two through-all saves matched.
The comparison refused both an injected through-all depth and the
retained pair when the live exposure ledger was included.

The current proposal replayed on both the guard and capture checkouts.
It held qualification because the frozen pair had no owner claim.
No fresh native capture, exposure changes, or registry publication ran.

See [working cut routing](WorkingConditionalCutRoute.md).

Use the [frozen owner cycle](ConditionalCutOwnerCycle.md) to retain the case and attempt ownership before qualification.
