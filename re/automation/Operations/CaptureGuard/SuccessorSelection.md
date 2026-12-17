# Passing successor selection

This is a successor-only patch stacked on PR #573. It does not install PR #572's supervisor handshake or supersede an active cohort.
Generation selects an eligible catalogue mode as well as a passing recipe. P02 requires qualification mode on the observed pin; 128 unique successor cases compiled offline in that mode, with native acceptance still unproven.
Do not apply both text transformations blindly: #572 replaces the same recipe-selection anchor.
A future combined candidate must retain #572's handshake and canary custody while using #573's memory API.

## Boundary deployment

1. Keep capture running. Stage `PassingSuccessor.py`, `PatchPassingGuard.py`, and a candidate made against the archived live guard's exact SHA-256 in a new directory. Retain all original files and hashes.
2. Run `CheckSuccessorSelection.py <unused-directory> <archived-guard>` and `CheckSevenAdmission.py <unused-directory>` with the operator's pinned interpreter. Inspect the complete candidate diff and compile it.
3. Wait for a naturally stopped/idle guard boundary. The guard launcher must hold its established ownership mutex. Verify exact owner identities, zero open attempts across managed ledgers, and zero SLDWORKS processes. Recheck all three under the mutex immediately before replacement. Do not pause, stop, relaunch, or adopt an active capture to reach this condition.
4. Preserve deployment/source/config pins, sealed cohort bytes, fallback history, publishers, status snapshots, counters, and no-progress baselines. Install only the reviewed guard candidate and selection module through the existing launcher custody path. Preserve the global startup ceiling. If any boundary condition is absent, leave the candidate staged.
5. Start only through the established launcher at that boundary, then verify advancing shared-read status, unchanged sealed hashes, selected report hashes, accepted decoder progress, and successor host receipt. Native acceptance remains unproven until the new batch settles numerically.

This task does not implement an automatic boundary deployment service. No live deployment was performed.
Run12's pinned supervisor lacks #572's cooperative handshake. Safely superseding it at an ordinary batch boundary therefore remains unavailable through this patch; let it drain naturally.

## Worker recovery

The fallback ceiling is global to the guard policy directory and survives cohorts and restarts.
Memory selection cannot lift it. No current promotion API exists.
At Run12 sealing, free memory was 13,439,143,936 bytes. The measured per-worker projection was 1,096,264,704 bytes with a 6,442,450,944-byte reserve.
Five workers required 11,923,774,464 bytes; seven required 14,116,303,872 bytes.
Thus five fit memory, seven did not, and the startup ceiling admitted only three.

A future reviewed recovery mechanism must retain the old failure receipt and bind promotion to a fresh fix-bearing clean source pin and exact host hash.
For each higher rung, use the owned native mutex path in an independent canary after all active capture drains.
Require the requested concurrent worker count to be observed; successful owned startup/attachment, reopen, edit, save and exit for every phase; no registration timeout, attachment mismatch, unexpected native exit or forced stop; healthy independent controls and numerically accepted fresh-process cases; and retained process identities, lifetime/report hashes and sampled memory.
Seven requires its own measured seven-worker canary, not extrapolated five-worker success.
Use the existing projected-memory admission and live launch checks; the 1.5 GiB hard floor is not a replacement for the 6 GiB admission reserve.
Only a separate reviewed, identity-bound recovery transition can authorize lifting the ceiling to five or seven. This task neither fabricates that evidence nor changes custody automatically.

## Throughput decision

The Run12 plan contains 43 thin, 43 midplane and 42 two-direction revolve cases.
At the two-completed-batch snapshot, 16 of 24 cases passed: thin 0/7, midplane 7/8, two-direction 9/9.
Thin consumes 33.59% of the planned case slots and 29.17% of these observed slots without accepted output.
There are 104 planned cases beyond these batches, including 36 thin cases.
Under equal case cost and unchanged failure behavior, replacing thin work alone saves 36 case slots; the break-even boundary downtime is less than 34.62% of the remaining capture time.
This is an estimate, not measured per-variant wall time or guaranteed successor acceptance.

The economic preference is a passing-only successor if a proven cooperative boundary exists and downtime is below that bound.
The current operational recommendation is to let Run12 finish as-is, decode every accepted part, and stage passing-only successor selection for the next safe launcher boundary.
Do not interrupt capture to chase the estimated savings. A future #572 combined deployment can change the boundary options only after its compatibility and native custody gates pass.
