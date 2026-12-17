# Assess admission for competing extrusion controls

The working-file extrusion runner reports an `eligibility` record for
each frozen competing intent in `Challenges.json` under
`extrusions.intents`. It checks the raw intent against the read-only
reservation ledger and reports disjointness and ownership for the two
exact cases. Checks include the frozen exposure snapshot, live exposure,
cohort plans, native claims, the guard, and the fixed owner allowance.
A held intent keeps its reservation and has an empty `pending_request`.

The report can reuse a byte-identical capture-plan proof and its challenge
from `Rules/ExtrusionIntents/Replay` under both clean, pinned checkouts.
With no matching proof, `plan_proof` is `unavailable`. The guarded
dispatch path still replays the plan before preparing any capture. The
blind control cycle continues through the working SDK in the same process.

Sealed evidence is checked against the exact normalized case, owner slot,
report, archives and resolved-feature streams. The existing ingestion
transaction can claim disjoint tokens from a sealed report when their
reservation has no conflicting owner. Qualification still requires that
transaction and independent native comparisons.

## Offline verification

At `3bee0933088a966f0dc34cc63ec1a8f6652b938d`, the `RunExtrusionPairs` process checked the four retained
midplane, offset-start, thin, and two-direction intents against the live
read-only exposure registry and guard. All eight reserved cases were
disjoint and owned. All four saved proofs matched. The Run37 hold and
zero budget left every request empty with no dispatch. The prepared
blind control cycle reported its zero-budget hold. The process finished
in 24.79 seconds within its 420-second launcher timeout. A copy of the
retained offset-start intent in a scratch directory with no cache still
reported both owned, disjoint cases and no request.

No new native capture or qualification was performed. No sealed fresh
pair was available to exercise seal ingestion.

See the [intent filename detail](../../../../../Gotchas/Research/Workers/SolidWorks/Extrusions/ExtrusionIntentFilename.md).
