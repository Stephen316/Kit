# Group saved edits by desktop trial

The SOLIDWORKS desktop research command groups saved edits from the same
trial in one fresh verifier when they fit the file limit. If one trial has
more saved edits than the limit, separate verifier processes handle its
remaining files. Each saved file keeps its original case and edit index.
The report and recovery ledger keep the existing case order.

Use the existing desktop batch command. Under `--native-schedule phased`, fresh
verification starts after the editor stage. Under `--native-schedule staggered`,
a trial becomes eligible when all its editor outcomes are known. Each saved
file still requires its own editor's confirmed exit. Independent groups can
use any available native slots under the existing resource limits.

A trial with clean native reopen measurements for all its saved files writes
`NativeReopensProvisional.json` in its trial directory as soon as the last
required verifier group completes. This observation is provisional while file
and evidence binding, readback, independent geometry checks and the closing
control still govern publication of either writer receipt. The campaign
summary records time from command start to the first provisional native
reopen milestone, first passing trial and last passing trial. The actual
command elapsed time continues to include failed attempts and shutdown.

The retained 24-trial run used four verifiers with 24 files per process.
Each verifier had one role from every trial. The stored process records place
the first verifier's exit 114 seconds before the last. Grouping by trial lets
one complete group deliver evidence covering up to six four-file trials.
The 114 seconds measure the old schedule. Measure a new licensed run to
compare actual wall time and provisional latency.

On source revision `bfe91fcb92135610e5b2c690441b1560c15b19e9`, a replay
used the 96 original and 96 saved observations from that run. It started
disposable Windows Python processes with confirmed exits for the scheduler's
editor and verifier requests. The phased pass produced four 24-file groups,
with six complete trials per group and all 96 canonical source and save
hashes preserved. In the staggered pass the first two trials reported
provisional completion while the remaining two were still waiting for inputs.
With a three-file cap, four oversized trials used six verifier processes. A
contaminated reopen warning withheld the affected trial's provisional marker.
A second replay passed all four cases through the canonical verification
report with two healthy controls. The trial's provisional marker was
present before the closing control ran. Injecting a closing-control
load warning made the final report `invalid_batch`. These process replays
do not establish licensed application throughput.

The compatibility suite passed both file-cap scenarios in 8.96 seconds.

## Combined native measurement

The combined reader, writer and trial grouping runtime at
`4b62d9eedbe657cbc385e4d1317eb2f040c35ade` completed all 24 trials.
Its four verifier processes each handled all four saved files for six
trials. SOLIDWORKS independently measured 96 originals and reopened 96
saved edits. The command published 48 writer receipts and both controls
passed.

The first provisional marker appeared at 549.900 seconds. The last appeared
at 689.265 seconds, a gap of 139.365 seconds within that run. The first final
pass arrived at 728.144 seconds, and the last arrived at 740.477 seconds.
The command took 742.026 seconds. The matched historical command took
555.034 seconds. This single combined run shows that the grouped processes
can expose provisional results early in the verifier phase and that overall
time increased in this sample. Its preparation took 306.969 seconds
compared with 191.069 seconds in the historical run. The timings do not
isolate the effect of any one change.

The complete `BatchResult.json` SHA-256 is
`733725a56780ce19f25e4bf0975ca0e03e7fa69c1307685f2fbcb9a7e5b3b96c`.
The native verification report SHA-256 is
`85df51ff73a1907c8c80f4a9813b268ffcb31276d761e18834832277fda67e37`.
