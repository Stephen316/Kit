# CI speedup history collection timeout

## Expectation

The installed `ci-speedup` audit collects GitHub Actions history and renders measured findings for this repository.

## Actual behavior

On 1 December 2026, the full audit stopped while collecting workflow runs and job details.
The installed `scripts/run.py` applies a fixed 900-second timeout to each child step.
Its output reported `step timed out after 900s` and `collect_runs exited 124; stopping`.
The driver removed its partial findings file. No measured findings or report were produced.
The audit used the approved request-budget override; the failure was a process timeout, not a reported API quota rejection.

The audited checkout was `71c8b163d97b126d1fd224f856e19da5274b8a8c` on PR 448.
The collector also warned that this branch's workflow YAML differs from the default-branch history being sampled.
That warning must qualify any later results from this checkout.

## Workaround and limits

The installed runner has no documented timeout override or history-collection resume option.
Its `--target` flag does not reduce collection depth.
Do not render partial data, infer clean CI, or claim measured savings from this failed audit.
A supported longer collection window or resumable collector is needed before repeating this full audit.
An independent audit remains separate evidence and must state its own sampling limits.

See [the bounded queue change](../../../Changes/Ci/Testing/EarlyQueueRegressions.md).
