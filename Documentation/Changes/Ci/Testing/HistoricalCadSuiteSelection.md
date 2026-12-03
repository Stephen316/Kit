# Historical CAD suite selection

Manual source audits may select revisions from before the cold SOLIDWORKS CLI and public Fusion rim-fillet suites existed. The Windows roster selector now applies the existing historical-suite check to these two patterns.

Only `workflow_dispatch` may omit an absent suite. If the suite exists at the audited Git revision but has no collected cases, selection still fails. Merge-group and push selection still require matching cases.

The change preserves the shared planner, platform shards, reports and acceptance gates. Twelve local process cases passed using the workflow's actual Bash selector against temporary Git revisions and collected rosters: absent historical suites, present but uncollected suites, missing suites on push and merge-group candidates, and matching suites. Remote Windows execution and merge-group acceptance remain pending.
