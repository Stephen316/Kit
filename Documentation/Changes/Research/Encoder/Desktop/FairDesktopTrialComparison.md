# Matched SOLIDWORKS desktop trial comparison

On one licensed Windows desktop, the updated batch averaged 619.5 seconds versus 652.2 seconds before the change.
Both updated runs finished sooner than both baseline runs.
The mean full-command time fell by 32.6 seconds (5.0%).
Throughput based on mean wall time increased from 132.5 to 139.5 verified trials per hour (5.3%).

## Setup

The December 5, 2026 comparison ran baseline, updated, updated, baseline.
The baseline was `9ccabd711a73afd597dfe3d474c38c709afa3907`.
The update was `95cba78cefb88cbd2bf043d95ffe6c5067c8dc31`.
The update combines [trial-grouped fresh reopens](TrialGroupedFreshReopens.md) with [writer source and native measurements reuse](DesktopMeasurementReuse.md).
Both revisions used the same SDK and CLI trees, installed `kit.exe`, source and part template.
Each command used the same 24 ordered depths and options with fresh output and temporary directories.

The same licensed Windows desktop ran SOLIDWORKS 2026 throughout the series.
The page file stayed fixed at 16 GiB, and the measured commit limit stayed at 47.9 GiB.
The process affinity and high-performance power plan stayed fixed.
The [benchmark record](../../../../../re/automation/Acceptance/DesktopWriterReuse/FairComparison.json) lists the ordered inputs, settings, and per-run observations. Raw receipts remain with the local benchmark archive.

## Results

| Run | Revision | Full command (s) | Inner campaign (s) |
| --- | --- | ---: | ---: |
| 1 | Baseline | 651.610 | 641.809 |
| 2 | Updated | 629.667 | 619.383 |
| 3 | Updated | 609.405 | 601.050 |
| 4 | Baseline | 652.716 | 644.562 |

The external monotonic timer covers the installed CLI from process launch through exit, including initial source preparation.
The inner campaign timer starts later.
The two adjacent before/after differences were 3.4% and 6.6% shorter, with the baseline first in one pair and last in the other.

| Measurement | Baseline mean and range (s) | Updated mean and range (s) |
| --- | ---: | ---: |
| Full command | 652.2 (651.6–652.7) | 619.5 (609.4–629.7) |
| Inner campaign | 643.2 (641.8–644.6) | 610.2 (601.1–619.4) |
| Reader | 11.9 (11.5–12.3) | 12.3 (11.3–13.4) |
| Builder | 241.5 (241.2–241.7) | 236.0 (235.9–236.1) |
| Writer and staging | 21.9 (21.4–22.4) | 19.0 (18.5–19.4) |
| Preparation wall | 241.5 (241.2–241.8) | 236.0 (236.0–236.1) |
| Verification | 612.3 (609.9–614.7) | 565.1 (561.9–568.3) |
| Checks and receipts | 14.4 (13.7–15.1) | 13.9 (13.7–14.0) |

Mean verification time fell by 47.3 seconds.
Some stage intervals overlap.
The updated revision published its first provisional reopen at 521.698 and 504.563 seconds.
The respective first-to-last provisional intervals were 42.249 and 41.202 seconds.
The baseline did not record this milestone.
Each run passed 24 research trials, 96 original measurements, 96 fresh reopens and 48 writer receipts.
Both controls passed in every run. The audit found zero retries and confirmed every owned process exit.
The baseline wrote zero writer source-reuse records. Each updated run wrote 24.
The existing reader cache recorded 23 hits per run at both revisions.

## Limits

The measured difference applies to the combined changes on this host and input set, with two repetitions per revision.
The comparison leaves individual change effects and restart or archive recovery performance unmeasured.
The trial receipts carry `conversion_qualified: false`.

A separate baseline pilot passed all 24 trials in 798.324 seconds.
A concurrent full checkout used the system drive during that pilot and reduced its free space from about 1.64 GiB to 0.25 GiB.
The pilot evidence was retained and excluded from the timing comparison.
The four-run series restarted in a reserved window with about 14.36 GiB free on the system drive.
See the [concurrent checkout finding](../../../../Gotchas/Research/Workers/SolidWorks/Verification/ConcurrentCheckoutContaminatesTiming.md).
