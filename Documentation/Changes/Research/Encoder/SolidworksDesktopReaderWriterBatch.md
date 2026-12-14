# Batched SOLIDWORKS reader/writer verification on one desktop

The opt-in `solidworks-batch` research command measures independent depth edits to one pinned, generated line-loop blind boss. A resident reader produces a pinned source document. The optional [source cache](Desktop/CampaignSourceDecodeReuse.md) records each reuse in a trial-specific file. A native builder creates the two references for each trial. Large waves can distribute reference creation across several builders. The writer emits a reconstruction and an edited candidate per trial.

In the two-trial configuration each original opens in an initially empty process. Larger editor groups stage distinct originals in one initially empty process. The worker rebuilds, measures, edits each driving parameter, saves it, restores the parameter and records the result. Fresh verifiers reopen groups of saved files and retain them through the last observation. In the [staggered schedule](Desktop/StaggeredDesktopVerification.md), each saved file becomes eligible when its own editor has exited. Use the phased schedule to wait for every editor in the wave. The [preparation schedule](Desktop/StreamedDesktopPreparation.md) controls whether editors can start while later trial references are still being built. Both ends of the batch measure the same known control in separate processes. The coordinator checks file hashes, shape, semantic readback, process identity and independent prism measurements.

In the two-trial configuration each original opens in an initially empty process. Larger editor groups stage distinct originals in one initially empty process. The worker rebuilds, measures, edits each driving parameter, saves it, restores the parameter and records the result. Fresh verifiers reopen groups of saved files and retain them through the last observation. A group keeps the saved files for a trial together when they fit the configured limit. See [trial grouping and provisional timings](Desktop/TrialGroupedFreshReopens.md). In the [staggered schedule](Desktop/StaggeredDesktopVerification.md), each saved file becomes eligible when its own editor has exited. Use the phased schedule to wait for every editor in the wave. The [preparation schedule](Desktop/StreamedDesktopPreparation.md) controls whether editors can start while later trial references are still being built. Both ends of the batch measure the same known control in separate processes. The coordinator checks file hashes, shape, semantic readback, process identity and independent prism measurements.

A separate, empty SOLIDWORKS instance stays ready for the campaign. Its worker keeps the COM reference alive until the campaign exits. Every measured file still belongs to a separate builder, editor or verifier. The worker limit counts active work instances, so two workers with standby can produce three simultaneous native processes. The [large-batch controls](Desktop/LargeDesktopSolidworksBatches.md) allow more work instances, grouped original editing and CPU/RAM-aware admission. Use `--no-standby` to measure a desktop that becomes empty between batches of work.

After a worker has written its observations, the coordinator forcibly terminates the specific SOLIDWORKS process it launched and waits for exit. The lifetime record distinguishes deliberate termination, a crash and a timeout. Windows jobs also release the owned native and worker processes if the controller dies. A forced-controller-exit test with Windows processes confirmed the native root and the Python worker interpreter exited while a native breakaway child and an unrelated process survived. The command retries infrastructure failures in a fresh directory, up to three attempts when requested. A semantic or independent prism mismatch is recorded against the trial. All four expected and measured prism results are written before either writer receipt is attached. Replaying a measured batch with one expected depth changed produced zero receipts for the failed trial and two for the following unchanged trial. A healthy bracket permits the next batch to run after an incomplete verification. Incomplete attempts are retained and excluded from complete-path latency medians. A failed bracketing control stops the campaign.

## Running a campaign

Use the trusted Windows research checkout with its Python dependencies and a licensed SOLIDWORKS installation. Specify a committed `reconstruction.SLDPRT` or `edited.SLDPRT` alongside its matching writer manifest, a part template, an unused output directory and one depth per trial.

```powershell
kit research --root $checkout encoder-round-trip solidworks-batch `
  --source $candidate --output $output --template $partTemplate `
  --depth-mm 2.37 --depth-mm 3.83 --batch-size 2 --workers 2 --attempts 3
```

The desktop must be available when the campaign acquires the native oracle. The command admits 1–64 trials per batch, 1–32 native workers and up to 128 depths per invocation. A new batch starts when the previous batch finishes. Use `--launch-offset 5` to space process starts at least five seconds apart while measurements overlap. The default spaces starts by six seconds. Set the offset to zero to compare simultaneous starts. Increasing the worker ceiling makes more independent author, editor and saved-edit groups available. Larger batches keep each trial's two author controls together and distribute those pairs across builders by default. Offline writer and comparison phases accept a ceiling of 32 and select a width from currently available CPU and memory.

`BatchResult.json` records trial outcome and latency, shared stage times and total campaign elapsed time. Its `timing_summary` includes the median trial latency, median batch stage durations, amortized time per completed trial and verified trials per hour. Each batch preserves its case-level native verification report, observations, saved edits and process lifetimes. Two trials in one batch share a verification interval. Divide a batch duration by its completed trial count to calculate service time per trial. Use campaign elapsed time and the number of passing trials to calculate verified throughput.

Native admission reserves one logical core, 2 GiB of physical memory and 2 GiB of Windows commit headroom. It starts with separate working-set and commit budgets for each operation and file-count bucket. Three representative completions in a bucket enable adaptation based on recent and active peaks with 25% headroom. The [large-batch guide](Desktop/LargeDesktopSolidworksBatches.md) records the starting estimates. The scheduler uses observed fractional CPU demand and tracks outstanding launches, so independent work can exceed the number of logical cores when resource headroom permits. Utilization samples and the actual peak group count are recorded separately from configured ceilings.

A forced stop qualifies only the requested process disposal policy. Software that requires a normal native exit must use its existing acceptance procedure. An attached generic measurement receipt retains pending native qualification.

See the [saved trimmed-curve readback finding](../../../Gotchas/Research/Workers/SolidWorks/Verification/BatchedSavedTrimmedCurveReadback.md) for a reproduced difference between native and reader results.

## Measured desktop comparison

SOLIDWORKS 2026 build 34.4.1 ran ten matched depths per configuration. Each parallel batch measured two trials together. The latency columns show the time a trial waited. Verified throughput includes startup, retries, incomplete attempts and shutdown.

| Configuration | Passed | Median verification (s) | Median trial total (s) | Campaign wall time | Verified trials/h |
| --- | ---: | ---: | ---: | ---: | ---: |
| Serial baseline | 10/10 | 127.6 | 144.6 | 24m 54s | 24.1 |
| No standby, 0 s offset | 0/10 | 205.5 | 242.0 | 21m 06s | 0.0 |
| Standby, 0 s offset | 2/10 | Incomplete | Incomplete | 11m 04s | 10.8 |
| Standby, 6 s offset | 10/10 | 120.9 | 143.8 | 13m 01s | 46.1 |
| Standby, 12 s offset | 10/10 | 149.2 | 172.3 | 14m 33s | 41.3 |

The fastest two-trial-batch campaign used two work instances, an empty standby and starts 6 seconds apart. The pair shared verification, giving an amortized median of 60.5 seconds per trial and 72.0 seconds for the full path. The ten trials passed all forty saved-edit reopens and semantic comparisons.

The matched SDK combines the serial benchmark revision with two saved-body readback changes from [PR 464](https://github.com/TryUniCAD/Kit/pull/464). The research harness revisions and raw report hashes are recorded with the [per-trial results and stage timings](../../../../re/automation/Acceptance/DesktopReaderWriter20261204/Timings.json). The report also retains the separate 123.1-second profile of serial trial six.

A separate two-trial run on PR revision `13b6a7434` exercised the final Windows job ownership path. All eight native edit and fresh reopen cycles passed and all fourteen owned processes stopped. The PR checkout’s SDK passed four of the eight semantic cases. Offline comparison of the identical originals and saved edits against the retained native observations passed all eight with the matched readback repair. Main incorporated the readback change at `734bdc6c3`. Its complete `src` tree matches the SDK used in the benchmarks.

### Matched 24-trial comparison

A fixed-memory before/after comparison measured the combined trial grouping and measurement reuse changes.
See the [24-trial comparison](Desktop/FairDesktopTrialComparison.md) for all four full-command timings and the verification outcomes.
