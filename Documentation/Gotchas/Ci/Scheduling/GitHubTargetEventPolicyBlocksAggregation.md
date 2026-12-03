# GitHub event policy can block the required aggregate report

GitHub began enforcing its default public-repository `pull_request_target` restriction on December 2, 2026.
The existing trusted metadata workflows can fail during startup without creating a job or check run.
A summary of visible check runs can therefore report success while required `CI Agg` is absent.

PR #441 demonstrates this at head `dcb0e0c2ffbecb98a73ad5c7c192f34d7442103b`.
[Aggregate run 46996540406](https://github.com/TryUniCAD/Kit/actions/runs/46996540406) reports the policy restriction before any job starts.
The native branch rules still require `CI Agg`, so enabled auto-merge does not establish queue enrollment.

Inspect workflow-run conclusions as well as native check runs before declaring readiness.
Keep the aggregate requirement enabled.
An administrator can explicitly authorize a narrowly scoped event policy for trusted metadata-only workflows.
Policy changes require separate authorization under the repository security rules.
Recheck the workflow code and its trusted checkout before allowing a privileged event.
Alternatively, migrate to an appropriate safer event while preserving the trusted-code boundary and every required report.

See [GitHub's event security policy](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target).

The administrator approved the exact nine-workflow exception on December 3, 2026. Creation and separate readback verified active repository policy `20467`. The [policy entry](../../../Changes/Ci/Scheduling/TrustedMetadataEventPolicy.md) retains the exact request. Branch protections and native queue acceptance are unchanged.
