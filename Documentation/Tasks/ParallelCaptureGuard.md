# Prepare parallel capture for future cohorts

Use this procedure for the research keep-alive guard.
It does not change production conversion or qualify native output.

1. Verify the pinned serial host and the scheduler's supported desktop options.
2. Create a separate host that changes only `desktop_workers` from one to five.
3. Keep `desktop_group_size: 1`, `desktop_schedule: staggered` and `verification_mode: fresh_process`.
4. Preserve the 1800-second oracle wait and all resource controls.
5. Record both host paths and SHA-256 values under `generated_host_policy` in candidate deployment data.
6. Run `PatchParallel.py --source ORIGINAL --output CANDIDATE` with new output paths.
7. Run `CheckParallel.py ORIGINAL` with the guard interpreter.
8. Retain the candidate, smoke result and hashes before attempting handover.
9. Verify stopped-guard custody using the machine's existing recovery procedure.
10. Archive old evidence and seal new adoption receipts for every surviving launcher.
11. Preserve pinned cohort files, original launch baselines and current refill counters.
12. Install the candidate with `ParallelHost.py` and `SharedStatus.py` only after those checks pass.
13. Launch detached through the documented WMI process creation route.
14. Verify process identities, advancing share-safe status and unchanged cohort hashes.

The serial and parallel records each contain `path` and `sha256` strings.
Existing cohorts retain their sealed hosts.
New cohort receipts include `generated_host` with the selected path and hash.
`ParallelHostFallback.json` records a permanent selection of the serial host after qualified startup failure evidence.
Read that receipt before interpreting later throughput results.

If the guard remains live without a verified handover path, preserve it and report deployment blocked.
Do not terminate a capture, supervisor or launcher to create an idle boundary.
Five workers is a ceiling subject to native resource admission.
Measure actual process concurrency, free physical memory and commit headroom during acceptance.
The existing seven-GiB supervisor admission floor remains unchanged.
The focused smoke does not establish a safe five-process native memory envelope.

See the [change entry](../Changes/Research/Operations/ParallelCaptureHost.md) and
[deployment reload gotcha](../Gotchas/Research/Supervisor/CaptureGuard/GuardDeploymentReload.md).
