# Route working cut owners into conditional P04 planning

`CutFindings` reads a strict working-file receipt and its matching
document. It requires a typed cut and a resolved-feature record span.
An unresolved finding must point to that same owner. Boss findings
cannot start the P04 route.

`PlanWorkingCut` accepts the cut findings from a working-file batch.
It verifies the current validation report, guard snapshot and retained
cut build. It reuses the full conditional replay and existing capture
planner. The result retains disjoint proposals for owner review.
The planner grants no native authorization or rule admission.

## Offline process evidence

At revision `bf9cb6b2e73db7a7f8ce523a3f67ce3a43bfdadc`, separate
reader processes produced strict receipts for an existing blind cut,
a through-all cut, and a boss-only part. Each cut produced one P04
finding. The boss produced zero. Partial receipts produced zero
findings, and the classifier refused a changed document digest.

The two findings used one replay of 650 blind and 65 through-all saves.
The current validation baseline yielded two ten-token proposals with
the feature still held by the native owner. The working proposal report
had SHA-256 `93f27bb59943925ea404cc43a6e4fb7f8d5e85a100956f1974b99f43389ac318`.
No native calls or exposure updates occurred.

See the [shared extrusion qualification marker](../../../../../Gotchas/Research/Workers/SolidWorks/Extrusions/CutOwnerRouting.md).

Use the [retained replay cache](ThroughCutReplayCache.md) to reuse unchanged evidence across runs.

Use [sealed conditional validation](SealedConditionalCutValidation.md) when both owner reports are available.

Use [qualified unseen cut projection](QualifiedUnseenCutProjection.md) after the owner pair seals and the working build has evidence.
