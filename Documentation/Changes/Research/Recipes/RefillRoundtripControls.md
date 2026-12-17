# Roundtrip-exact independent refill controls

## Behavior

The independent refill selector generates controls on a deterministic binary lattice.
The lattice uses multiples of five so ordinary five-percent edits remain binary fractions.
Each compiled baseline parameter and independent edit must also pass an exact decimal conversion check.
The decimal coefficient and power-of-ten divisor must each fit exactly in binary64.
The selector rejects other candidates within the existing sixteen-attempt pool.
It does not round compiled edits or relax native verification.

Repeat `--slot RULE` on `RunRefill.py` to restrict follow-up assignments to specified frozen registry slots.
Unknown slots refuse publication.
Omitting the option preserves consideration of every frozen slot.
The output records `requested_slots`.
The callable `SelectRefill` accepts optional `slots` after `reserved`.
All exposure, reservation, failure, parked-feature, and exclusion guards still apply.

## Use and verification

Use Python 3.14 with the existing frozen supervisor and exposure store.
Keep previous selections reserved and choose an unused output directory.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/RunRefill.py --supervisor SUPERVISOR.json --store Exposure.sqlite3 --baseline BASELINE --reserved Previous/Selection.json --slot move-body --slot revolve-two-direction --output OUTPUT
```

`CheckRefill.py` accepts the same slot and reservation options.
On Windows, add `--numeric-boundary` to exercise the actual .NET Framework JSON boundary without CAD.
This verifies compiled baseline and edit controls through `JavaScriptSerializer`, `Convert.ToDouble`, and serialization in Windows PowerShell.
The known failing edit must change, while every selected control must remain exactly equal.
The process verifier also checks deterministic replay, finite exhaustion, exposure, prior reservations, unknown slots, failed rules, and unchanged live inputs.

The [precision finding](../../../../re/automation/Acceptance/RefillPrecision/Finding.md) records the retained source failure and executed verification.
The [guide](../../../Reference/Research/SolidWorksRecipeDiscovery.md) describes owner dispatch boundaries.

## Limits

The exact decimal check is conservative and can exhaust a pool early.
The selector creates research proposals only.
No native calls, qualification, production support, or conversion acceptance are established.
The native owner must check current rule qualification and select the remaining unqualified slots.
No live ledger, supervisor, allowance, shared register, or qualification implementation changes are included.

Source and command review covered the changed instructions.
Rendered review, representative-user evaluation, and full language-standard conformance remain unassessed.
