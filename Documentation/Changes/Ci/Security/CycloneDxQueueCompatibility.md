# Validate the locked CycloneDX command before queue enrollment

The CycloneDX 9 update removed the deprecated `--outfile` option.
Queue candidate `443e686e988d150f1b8d8234c9c503619f80045b` failed both CycloneDX SBOM and Grype before either job could generate its manifest.
The [failed SBOM job](https://github.com/TryUniCAD/Kit/actions/runs/47071975064/job/144134096451) records the rejected argument.
The [upstream changelog](https://github.com/CycloneDX/cyclonedx-python/blob/main/CHANGELOG.md) identifies `--output-file` as its replacement.

Both jobs now invoke the same runtime SBOM script with `--output-file`.
The script exports the locked runtime requirements and generates validated, reproducible CycloneDX 1.6 JSON.
The Grype vulnerability scan and every existing queue acceptance requirement remain enabled.

PRs run the same script in the new SBOM CLI compatibility job with the pinned Python and locked scanner dependencies.
This process smoke check detects incompatible CLI updates before enrollment.
It does not replace the complete candidate security scans or claim that dependencies are vulnerability free.
The phase inventory registers the job for PR validation and permits its deliberate absence from queue validation, where both real consumers execute it.

The shared script passed with pinned uv 0.12.5, Python 3.11.15 and locked CycloneDX 9.0.0 in 3.46 seconds.
The output is validated CycloneDX 1.6 JSON containing the locked runtime dependency.
The [source-bound smoke record](CycloneDxQueueCompatibility.json) retains the script and manifest hashes.
Automatic approval review rejected the local policy-test invocation as prohibited unit tests; those local checks were not run.
Current-head hosted checks, review and native queue acceptance remain pending.
The owning planning record is `SbomCliQueue20261203` in `Documentation/Planning/Links.json`.
Native project synchronization is pending because the available credential lacks project access.

The initial repair head `06ecf9a47d561b2f7796a796445cda041309728b` passed all 73 visible PR checks and received configured approval.
GitHub rejected queue enrollment because that review was stale after the merge base changed.
Current main `1265e8fe8dabdbb3f765c23c8aab69f2afd92aab` is integrated, preserving its semgrep update and the SBOM repair.
Fresh integrated-head CI and approval remain required before actual enrollment.
See the [merge-base approval gotcha](../../../Gotchas/Ci/Scheduling/ReviewApprovalMergeBase.md).

PR #453 subsequently moved independent queue scans behind shared workload admission and added PR policy validation.
That main integration retains both PR policy validation and SBOM CLI compatibility, both task claims and regenerated planning views.
The two SBOM consumers keep their shared script and inherit the independent admission dependency.
Fresh integrated-head checks, approval and complete queue acceptance remain pending.
