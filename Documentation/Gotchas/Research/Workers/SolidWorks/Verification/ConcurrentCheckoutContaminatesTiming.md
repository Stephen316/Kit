# Concurrent checkout affects desktop timing conditions

## Expected behavior

Holding other native campaigns and heavy reader commands gives the Windows desktop a quiet timing window.

## Observed behavior

A separate chat created a full checkout on the system drive during the first baseline pilot.
Free space fell from about 1.64 GiB to 0.25 GiB while the pilot competed with checkout activity.
The page file configuration and sampled commit limit stayed constant.
The pilot passed all 24 research trials in 798.324 seconds.
The external work made its timing conditions different from the comparison runs.
The measurements cannot assign the timing difference to the checkout alone.

## Workaround

Reserve the desktop, CPU and disk window for the complete run sequence.
Include Git checkouts, builds and large scans in the coordination.
Record available disk space and the commit limit during the runs.
After an interruption, retain the pilot results and process exits.
Repeat the complete comparison in fresh directories under the same memory settings.
The [matched trial comparison](../../../../../Changes/Research/Encoder/Desktop/FairDesktopTrialComparison.md) records the excluded pilot and the repeated series.
