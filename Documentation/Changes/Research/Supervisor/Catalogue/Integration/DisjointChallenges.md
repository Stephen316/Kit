# Prepare disjoint native challenges offline

From a clean verifier checkout, pass the trusted validation report and hash,
the directory containing Exposure.sqlite3 and an unused report path.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/PlanChallenges.py --revision VERIFIER_SHA --store STORE --validation Validation.json --validation-sha256 TRUSTED_SHA256 --output REPORT
```

The planner groups empty two-case validation gaps by recipe and verifies
native field variation on a retained control. It checks case identities against
sealed plans, claims and exposure tokens. A separate process in the pinned
capture checkout compiles each proposal through BuildAuthorPlan.
The output is a proposal only. Exit 3 preserves the holds. No jobs are
submitted and no exposure is reserved. Recheck ownership before any use.
Only a separately admitted explicit case can proceed under the native owner.
Stop after one return or refusal and reassess the evidence.

Two [verified runs](../../../../../../re/automation/Acceptance/MeasuredSource/DisjointChallenges.json)
produced identical report bytes. Ten discovery inputs cover seven requested
rule comparisons across five recipes. The [blind cut owner](../../../../../Gotchas/Research/Supervisor/CaptureGuard/BlindCutOwner.md)
changes within its bundle, so that recipe has no proposal. Run37 holds all
six scopes. Discovery mode is preserved. These inputs are outside the current
qualification and holdout launch modes. No native acceptance is implied.
