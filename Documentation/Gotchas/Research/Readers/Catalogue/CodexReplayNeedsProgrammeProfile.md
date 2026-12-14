# A catalogue advisor does not replay a decoder repair

## Expectation

The existing `--advisor codex` option can appear to repair a saved catalogue case automatically.

## Actual behavior

The advisor can return a proposal for a parked inference job.
It does not run the grouped decoder candidate check.
The grouped check needs the retained catalogue result, its original object store and the repair profile.
The source-depth desktop benchmark uses a different execution path.

## Workaround

Use the [SOLIDWORKS repair procedure](../../../../Tasks/ResearchCommandLine.md#request-codex-repairs-for-saved-solidworks-cases) to enable grouped replay.
If the run stops before replay, keep its output and inspect the recorded request and proposal.
Resume with the same profile to reuse recorded proposals.
