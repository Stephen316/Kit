# Runtime metadata preflight

Research programmes and direct catalogue launches now reject a checkout with missing,
empty, unreadable or linked `pyproject.toml` or `uv.lock` before creating a run or
dispatching native capture. Resume checks the same prerequisites; pause and stop
remain available to drain an incomplete runtime. A separate capture-priority
controller root is checked as well.

Investigator sparse worktrees explicitly include both files and check them on
creation and reuse. Run `python -B re/automation/RuntimeMetadata.py --root CHECKOUT`
for the same check without starting work. Restore missing files from the pinned
revision and retain their sparse inclusion before retrying. The check never edits
source, requeues jobs, or recaptures completed samples.

The incident runtime omitted both files from its sparse selection, causing twelve
decoder jobs to fail in `FailureRecovery/Fingerprints.py` before reading inputs.
Its original revision was `c4978ddfe85e8b1dd61dfaa341481dee37b2cf54`.
Restoring committed metadata made that fingerprint calculation succeed.

Process coverage uses an actual Git sparse checkout, rejects omitted metadata,
accepts explicitly restored paths, and checks that programme calls with either
file missing create no output directory. It is registered in the existing shared
CLI research suite; remote execution is pending. Local syntax and diff checks do
not establish CAD output acceptance. This checks metadata availability, not all
runtime dependencies or semantic decoder completeness.

The normal launcher runtime has the same preflight installed locally at
`5df8f5affe1a7a9be754eea0550d109bc7ae8547`; its SDK bytes and existing
programme state were preserved. Both that runtime and the incident runtime
passed the metadata availability command without launching work.
