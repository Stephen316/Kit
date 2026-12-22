# Bounded projection advice

From a clean, pinned research checkout use a trusted operator configuration
and an unused output outside the shared ledger. This opt-in command may
spend one authorized Terra 6.1 low-effort call. It cannot dispatch capture.

```powershell
python -IB re/automation/Investigator/ProjectionAdvice.py config.json decision.json --config-sha256 $approvedDigest
```

The configuration has six required keys. Supply `schema` equal to 1,
`controller_revision` equal to the full clean commit, the absolute
`report` path to a [training comparison](ParentContrasts.md), its raw
`report_sha256`, the absolute existing campaign `shared_ledger` path and
the investigator `authorization` object with mode, total_calls, basis and
approved_at. Pass the operator-approved SHA-256 of the raw configuration.
Preserve the same ledger and inputs on restart. Never create a fresh ledger
to evade a prior charge.

For multiple eligible pairs also supply a [pinned provider](SupervisedProjectionAdvice.md).
Without a provider, zero or one eligible pair still takes the deterministic path.
Optionally supply [prior_reports](ProjectionAdviceReuse.md) to exclude
previous measurements. Only two to sixteen eligible pairs can trigger
a model request. The runner rebuilds
the proposals and checks registration against the current planner. The
provider receives opaque pair IDs and categorical and numeric summaries.
It can select one whole pair or hold. Other actions and inconsistent
reasons fail. A saved response is rechecked against its request, schema
and local inputs. An interrupted charge requires reconciliation. A shared
Stop.json or Pause.json blocks the command.

Output is a local recommendation only. The operator must trust the original
report and configuration. This command does not authenticate native captures,
run a live supervisor, access blind measurements or grant acceptance.

## Offline verification

A Windows process replay of the clean controller used a provider stand-in
and the five-case training report. Two launches reused one charge and
returned identical two-plan recommendations with dispatch disabled.
An unrelated choice and a missing response each retained one charge and
produced no output on either launch. A stop marker and an exhausted
cumulative allowance prevented calls. The real provider, native host and
live deployment were outside the replay.

Use a limited authorization for model decisions. Keep the original journal and
[reservation binding](AdviceCharge.md) for restart.

See [working curve comparisons](CurveComparisonScope.md) for related training sources.
