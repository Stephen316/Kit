# Freeze the conditional cut validation pair

Use `ConditionalCutCycle.Run` with the P04 proposal, read-only exposure
ledger, exact native build and capture owner profile. Set the profile's
absolute owner directory and immutable allowance before the first run.
The allowance is zero, one or two capture attempts. The default call
prepares the pair without dispatch.

The cycle freezes two validation cases and their exact requests.
On restart it uses those same cases even if the discovery planner has
suggested replacements. Each enabled call submits at most one case
through the existing guarded capture owner. The cycle charges the slot
before submission. It waits for the matching sealed report after an
interruption. It does not retry the charged request.

After both cases seal, the cycle invokes the conditional qualifier.
The scalar rule stays held and the cycle does not publish to the registry.

## Offline verification

At revision `d5be183c8e5c68e95adcde4a1bb89ae030a9e610`,
the current P04 proposal produced a two-case validation freeze with
zero attempts. A separate process retained the original freeze after
receiving a changed proposal list. Another process refused a budget
change from two slots to one.

A task-owned interruption record consumed one slot. A fresh process
held it for owner recovery with the attempt count still one.
The retained comparison still passed 20 blind and two through-all
saves. The current unsealed pair held for its missing owner claim.
No live capture or shared ledger write ran.

See the [sealed conditional qualifier](SealedConditionalCutValidation.md).

Use the [disjoint case evaluator](DisjointCutAdmission.md) to prepare and inspect a pair before freezing its ownership.
