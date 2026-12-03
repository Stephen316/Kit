# Allow trusted pull request metadata workflows

GitHub's December 2, 2026 default public-repository policy blocked the existing `pull_request_target` workflows before any jobs started.
The required `CI Agg` report was absent even though all visible PR checks passed.

The repository administrator explicitly approved the exact nine-workflow event policy on December 3, 2026.
[Policy 20467](https://github.com/TryUniCAD/Kit/settings/actions/rules/20467) is active for `TryUniCAD/Kit`.
The [request payload](TrustedMetadataEventPolicy.json) records its exact workflow paths and allowed events.
Readback verified all nine paths and only `pull_request_target` and `merge_group`.
No other Actions policy existed when this policy was created.

The selected workflows aggregate CI, classify changes, publish the diff breakdown and apply metadata labels.
Their privileged execution uses trusted base code, not executable PR source.
The existing merge-group event remains allowed for the aggregate workflow.
Branch protections, required reports, workflow token permissions and native queue acceptance remain unchanged.
Other workflow paths retain GitHub's applicable default restrictions.

Creation succeeded at `2026-12-03T07:39:45.777+00:00` and a separate GET verified the persisted policy.
PR #441's documentation push restarts the metadata workflows on its new head.
Fresh current-head CI and configured approval remain required before native queue acceptance.
This policy does not supply code approval or CAD acceptance.

See the [startup-failure gotcha](../../../Gotchas/Ci/Scheduling/GitHubTargetEventPolicyBlocksAggregation.md) for diagnosis and event-policy boundaries.
