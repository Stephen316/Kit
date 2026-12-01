# Reconcile the automation register with the merged PR #288

PR #288 is merged, but the research automation register still described its
delivered steps as awaiting current-head checks.
This documentation correction records the merge and the steps the PR delivered.
It changes prose status text only and no code, check or acceptance gate.

PR #288, "perf(research): keep solidworks capture and decoding continuous",
merged as `ba0c2ef00e59043f91a51171409c0e91ecf2f8cf` on 2026-11-26 from head
`906bbc2d9e4f6b071fd2f9071a154d865bcd110e` on `codex/solidworks-capture-batching`.
The merge followed a green CI aggregate and maintainer approval by jdharcourt; configured bot approval absent.

The [research automation register](../../../Reference/Research/AutomationSteps.md)
records the delivered `A08c-ContinuousSolidWorks` capture results and the
measured `A08c-SolidWorksOpenRetry` startup recovery. The forced part-open
failure remains open. Both tasks and `A08h-PairedBatch` stay checking because
their exits require configured review and the approval is absent.
Their own change entries retain the measured evidence, and their remaining
limits stay explicit: broader feature qualification, full decoding and
conversion qualification, and the uninduced forced part-open failure.

## Planning freshness follow-up

The source correction changes the register inputs consumed by the current planning builder. Native queue candidate `a42472a45ac737758aa4aac000a50796523714c3` failed the valid production reconstruction scenario because its baseline generated views did not match those corrected inputs. A locked freshness check after integrating accepted main `5a566e4e066d7cf606f6e8568b2515acc91f2ea2` reproduced stale `Manifest.json`, `Tasks.jsonl`, `Claims.jsonl`, `BoardData.json` and `BoardData.js`. The repair regenerates the views from the combined source inputs and preserves exact before/after comparisons and every refusal assertion. It does not change the trusted generator or weaken acceptance.

Task `AutomationRegisterFreshness` is active, owned by jdharcourt for this repair; usehoplite remains the original PR author. The [bounded observation](../../../Planning/RegisterRefreshObservation.json) and `Links.json` record the branch, delivery PR, dependencies and exit. Native project synchronization is unavailable. Current-head verification and native queue acceptance remain pending; the completed PR288 scopes retain their existing limits.

At `392b2530afc937188f6fbb719e6ea0f2a36e0fad`, all seven real reconstruction/refusal process cases passed in 45.74 seconds on Python 3.14.7. The valid case uses the refreshed baseline; the six tampering, generator, added-module, unsupported-input, symlink and stale-base controls retain their refusal assertions. The [verification receipt](RegisterFreshnessVerification.json) preserves the before/after freshness results and exact tested revision. The [prose-status gotcha](../../../Gotchas/Research/Planning/ProseStatusViews.md) records the failure mechanism. Current-head CI and native queue acceptance remain pending.
