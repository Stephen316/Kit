# Install known startup recovery at the December capture boundary

## Purpose

Install the startup recovery from [PR #582](https://github.com/TryUniCAD/Kit/pull/582) on the December capture guard.
This procedure is for the Windows capture owner after an independent review.
It requires the [discovery default](DiscoveryResearchDefault.md) from [PR #586](https://github.com/TryUniCAD/Kit/pull/586).

The guard changes its active policy and state directory in one atomic replacement.
The recovery payload contains reviewed modules, a backup guard, and the append-only recovery state.
Discovery still uses batch-owned document reopen. Qualification and holdout still use fresh processes.
A batch-owned discovery cohort does not supply probation evidence for an advertised fresh worker rung.

## Before you start

Use the approved checkout and the existing Python environment at D:/Cg27A/Environment.
Keep the pinned stage source clean.
Know how to drain and restart the December guard as the runtime owner.
Keep the existing owner stop sentinel in place during the procedure.

## Activate and verify

1. Open PowerShell in the approved checkout.
2. Run the preflight commands. Expect the recovery to report installed false and the discovery default to report installed true.

```powershell
$python = 'D:/Cg27A/Environment/Scripts/python.exe'
$boundary = 're/automation/Operations/CaptureGuard/Boundary'
$installer = (Resolve-Path "$boundary/KnownRecoveryDefault.py").Path
$research = (Resolve-Path "$boundary/ResearchDefault.py").Path
& $python -B $installer verify
& $python -B $research verify
```

3. Request an admission-only drain using the existing owner procedure. Wait for the guard to settle naturally.
4. Activate under the owner stop sentinel. Keep the sentinel in place until verification succeeds.

```powershell
& $python -B $installer activate
& $python -B $installer verify
& $python -B $research verify
```

The installer holds both boundary mutexes through the change.
The stage helper checks the settled status, sealed cohort hashes, open attempts and native process ownership.
The installer measures free physical memory at that boundary.
It refuses activation if the recovered policy admits no rung with the six GiB reserve.
Activation publishes the payload first. The atomic guard replacement makes the payload active.
A repeated activation reports the same installed guard.
The installer does not remove the sentinel or launch capture.

Both verifiers must report installed true and the recovery guard digest in the table below.
Then restart capture. Rename Stop.json to an archived name; do not delete it. Start `RunGuardRestored.py` detached through `Win32_Process.Create`, as in README.Combined.txt step 6. Confirm that Status.json reports running with a live guard pid, that `KnownStartupRecovery/State/ParallelHostProgress.json` appears, and that `GuardCombined.stderr.log` gains no traceback. A drain without this refill step leaves capture idle.
Read Status.json and the State pointer files only through a share-safe open that allows read, write and delete sharing. A plain read can block the guard's atomic replacement.
Inspect the active pointer at D:/Cg27A/RuntimeGuard/KnownStartupRecovery/State/ParallelHostFallback.json.
The guard records host observation errors in Status.json as `host_observe_error` and keeps its last committed host pointer instead of stopping.
The recovery journal contains a byte-exact archive of the Run13 predecessor, including the Run11 history.
Run13 has an exact WER-bound single successful retry. Run11 has evidence of planned cleanup.
The recovered ceiling removes both historical drops. Each fresh cohort selection still applies the current measured memory limit.
After a new qualifying drop, the policy requires twelve fresh clean batches per rise and enough measured memory.
See the [startup recovery policy](../../../Reference/Research/ResearchSupervisor.md#capture-guard-startup-recovery) for the recovery and evidence rules.

## Upgrade an earlier install

Two live installs predate this version: the first install on 2026-12-12 (guard 6190fe68) and the WER matcher fix (guard 6dfca68a).
The first install's matcher stopped at the first unreadable WER report. A 2026-12-07 SLDWORKS report is denied to the capture user and sorts first, so every sldappu.dll 0x651a84 retry counted as a qualifying exit.
A second startup fault, at sldappu.dll 0x3F1017 under 0x685E61 during menu customization, is caught by SOLIDWORKS itself. The process exits with code 1 and WER records nothing.
The next session zips the SOLIDWORKS performance log into `%LOCALAPPDATA%/SolidWorks/CXPA` with the unhandled stack and the exit second.
The log has no process id. The matcher therefore requires native exit code 1, exactly one distinct exception block within two seconds of the observed exit, the unhandled flag, both frames and the 34.4.1.1011 archive name. It archives the matching zip in the recovery state.
Both signatures still need exactly one failure for the job and exactly one later successful retry by another process.

The upgrade replaces the changed modules, reclassifies the recorded drops, and then replaces the guard. It keeps the recovery state, journal and progress.
It refuses any guard other than a known install or the current recovery digest, and any module, payload or journal that does not verify.
Each recorded drop after the latest reclassification is checked against the live WER archive and CXPA logs. Drops that match a signature are reclassified from that checkpoint.
The reclassification keeps the checkpoint's observation floor. On its first pass the guard evaluates every failure it skipped while the ceiling was wrongly lowered, in end-time order.
Unexplained exits still count. Modules are published before the guard, so an interrupted upgrade leaves a guard that refuses to start. Repeat the upgrade in the same drained window to finish it.
The discovery verifier reports drift while an earlier recovery guard is still active.

Drain the guard as for activation, then run the upgrade under the owner stop sentinel. The installer measures free memory for the reclassification receipt.

```powershell
& $python -B $installer upgrade
& $python -B $installer verify
& $python -B $research verify
```

Both verifiers must report installed true. Then restart capture as described above.

On 2026-12-14 the replay of the live state reclassified Run18 and Run20 as WER-bound retries and Run21 as a CXPA-bound retry, restoring seven.
The first guard pass then dropped to five for an unexplained Run18 code 1 exit at seven, and to the one-worker host for an unexplained Run21 code 0 exit at three.
Those two exits have no WER report, no CXPA exception and empty worker logs.

### Startup exits never lower the rung

On 2026-12-14 the operator ruled that SOLIDWORKS startup exits are normal and random. The capture retries them, so they are not evidence of overload.
The guard now records every exit before attachment in its progress state as an ignored startup exit and keeps the current rung, whether or not its retry succeeded. It writes no fallback transition for them, so receipt nesting stays bounded.
Measured memory admission is the only limit on concurrency. A batch whose only failures are ignored startup exits still counts as a clean batch for promotion.
The upgrade also accepts the startup retry install (guard b2192365). It reclassifies every recorded drop whose handled lifetimes are all unchanged startup exits, with no WER or CXPA signature.
On 2026-12-14 the replay of the live state reclassified the Run18 and Run20 drops and restored the seven-worker ceiling. Its first observation pass kept seven and selected five from the measured memory.

## Restore

Use the same owner drain and both boundary mutexes. The checkpoint must be settled. After a crash or reboot, reseal it first, with an archived copy and a receipt.
Restore replaces the guard with the exact discovery-default predecessor. It rebuilds that predecessor from the reviewed backup and does not read the recovery payload or stage evidence, so it still works when those are missing or damaged.
The old policy, fallback pointer and routine host already have their original bytes.
The new directory stays on disk as recovery evidence. The restored guard reads the original fallback pointer.
A repeated restore verifies the same predecessor.

```powershell
& $python -B $installer restore
& $python -B $installer verify-restored
& $python -B $research verify
```

Expect installed false from the recovery verifier and installed true from the discovery verifier.
Before a full boundary release, restore the recovery layer first.
Then follow the [discovery-default restore procedure](DiscoveryResearchDefault.md) and the full release's own custody checks.

## If the procedure fails

Keep the owner stop sentinel in place after any refusal during the drained window.
Record the error and the outputs of both verify commands.
If activation stopped after payload publication, repeat activation in the same drained window.
The guard remains on its predecessor until the final replacement succeeds.
If the retained recovery has observed batches, a later activation requires a new review.
If bytes differ from the expected digest, preserve the files for review and stop.
Do not start a guard from a checkpoint whose status is other than settled.

## Reviewed pins

All file digests are SHA-256. The stage directory is D:/Cg27A/RuntimeGuard/CeilingRecoveryStage/CombinedPin-c545150cf.

| Item                                                         | Expected revision or digest                                      |
| ------------------------------------------------------------ | ---------------------------------------------------------------- |
| Stage Source git HEAD                                        | c545150cf6c8a7cf98080f2e6f8b39481c708893                         |
| Runtime GuardCombined.py before activation and after restore | f4931d6c75dfeb55fb070f04d8413102e3ddfa124caafa01886875097efde985 |
| Runtime GuardCombined.py after activation                    | 49d80caca1cec01b1e04c54750786c07ede540c1b4a645bdc8fb54995fc8a281 |
| Runtime GuardCombined.py of the first install                | 6190fe6804d252f1796cd73017b4227fd06b20d353822d4fda311f019957c45d |
| Runtime GuardCombined.py of the WER matcher fix              | 6dfca68ade2d652c41fd2492701d98586b985097ce5047aad1a91084ce076b5a |
| Runtime GuardCombined.py of the startup retry install       | b21923653cca77c5eba08af299e189fd1e2ada1d9a5234f7f682cd49d3606131 |
| Runtime CombinedDeployment.json                              | 524cf5d19887b0a952446246e148b4d8939963a96ffa6352c758393c8eb11d46 |
| Runtime ParallelHost.py                                      | d97f9de4c650c1c67003c751a2451852647d2b436127aeddff4a61a033d32671 |
| Runtime ParallelHostFallback.json                            | e2350bb63a9840c6f9b8e35476e64ef446be28f83af9a2ef9e5f3a9e9a04f7af |
| Runtime discovery host                                       | 43a317b4a8396d9ac7b432d25a20066d2e20d9992e8b769c5913549bd6dd8b91 |
| HostFresh.json                                               | b82b2ba2b9a1853da3c7823d1c8af9d6320b99a3c54de35b5f5896460308b168 |
| HostParallel3.json                                           | 468ce3cf6df5bd67f51cf74cd84bfba41c87b747adae67e154dc100f52cbba50 |
| HostParallel5.json                                           | a133b6df9e61d63f2334f7be089ba00b30fed24ee9d35f2fbb3dcb0ac0bd7405 |
| HostParallel7.json                                           | a8122c76cbbf60f6825c3163edc0f4e1d2210f5fa253c53ff87e1608f013e6d1 |
| Stage BundleOps.py                                           | 7ab4857fab931ec588e713d2a7c2a3ec0ee761a949b0dcef4ca0c03574559a8e |
| Stage CopyStatus.ps1                                         | 00475377db9d761bfb1c212fd547e10e24683a1cf33fe57af128bf9f2ad2aa34 |
| Stage Manifest.json                                          | cce9a3f644c8e62d1179923bb44877e4b6e0d5d5b61b950a56c8510d4a13aa43 |
| Stage Old/GuardCombined.py                                   | f86b76044eace02da72f0ab2f968d264c07d6e19a22b311ae15edcc9e21fc78c |
| Stage Reclassification.json                                  | 6d3bb0dec8703fb586f882ca6e5c4730c9767cf109838da79929c28f0f038187 |
| Stage Files/ParallelHost.py and active copy                  | bf85e6609bcad7f72d2efa150b2c5188b432fb816746c497758655cbe0a0450e |
| Stage Files/HostJournal.py and active copy                   | 2a5de0045face01737a0440517c054b464f74a7650d580dd827b8c68e4d37b2e |
| Stage Files/HostRecovery.py and earlier copies               | cd11f971f661655c9dfe9c98818b3b5c435c21da9996d06408b7231c769c2a54 |
| Source HostRecovery.py and active copy                       | ce01094c591a2e041352d3fd478f978e4a9daf64af027b9892012035b76ea78a |
| Stage Files/HostReclassify.py and earlier copies             | 16242d7156ebf702fb1e36ec1ed9db72a49b5716413154efe65b5bcb97d30122 |
| Source HostReclassify.py and active copy                     | 69088e42cd96155f71e334f75b2f45ef65e1a5ada02c4d8b9adccd9846652c4a |
| Stage Files/KnownWer.py and first-install copy               | 8b97a644cf9e581afe362d5d7dc44a92e55b98d796d1f742d0848c00ea1fd449 |
| KnownWer.py of the WER matcher fix                           | 9b61cf28d7c705290b16ee8cee9d089f23089cc905fb1780c24b9324899716c2 |
| Source KnownWer.py and active copy                           | 9109f3d81528bf1a6e16af74742df0255a753ae9569a0e2008215a9ddaa0cc51 |
| Stage Files/WerEvents.ps1 and active copy                    | 195538264f163c8d87fadfed4c80689719bb6844324917b2d7082d3e3ff1f061 |
| Runtime, stage and active MemoryAdmission.py                 | 4b3e7aab586a53267a09a33e4ca9c602d7054781f7ccb6622d27d6792fb8fd99 |

The pinned manifest also binds the full retained Run11, Run13 and WER file rosters and their digests.
The stop sentinel and sealed cohort hashes are checked against the manifest and settled checkpoint at every write boundary.
Recovery state digests depend on the observation time and measurements.
Each pointer must match its archive, and each archived predecessor must match the history back to Run13.

## Offline evidence

The [replay receipt](../../../../re/automation/Operations/CaptureGuard/Boundary/PreparationEvidence/KnownRecoveryDefaultReceipt.json) records the copied evidence and measured selection.
The replay verifies repeated activation and restore and rejects drift before replacement.
It upgrades a copy of each earlier install twice, resumes an interrupted upgrade, refuses a damaged module and restores from each install.
It matches Run18 and Run20 against the live WER archive and Run21 against its CXPA log. The unexplained Run18 code 1 exit matches neither.
It upgrades a private copy of the live recovery state and runs one guard observation pass to record the resulting ceiling.
It admitted seven fresh workers from 16,058,437,632 free bytes and preserved the six GiB reserve.
It calls the real cohort builder in prepare-only mode with the copied selection.
The 29-scenario filesystem recovery probe also passed against the pinned stage module bytes.
The result is process evidence. Live custody, activation, and native capture are operator work.

Run the replay with an unused receipt path.

```powershell
$replay = (Resolve-Path "$boundary/ReplayKnownRecoveryDefault.py").Path
& $python -B $replay --receipt "$env:TEMP/KnownRecoveryDefaultReceipt.json"
```

## Discovery uses the fresh host

Discovery cohorts previously sealed the routine host: one `document_reopen` SOLIDWORKS owner and one case per batch. Every third cohort therefore ran a single desktop while the recovery ladder allowed seven. Rendered guard `6a10c3a6e4c1062914e425eb92dd573551dcd045b50985fc711afaacc247a1b2` sends every mode through the rung that memory admission and the recovery ceiling select, so discovery runs `fresh_process` at the selected worker count. This matches how discovery ran before the research default layer, for example Run13 with three fresh workers. Sealed cohorts keep the host they sealed.

The refill rule now ignores pending captures in a cohort sealed to the routine host when it decides whether to prepare or start another cohort. A routine queue owns one desktop, so it no longer holds back a fresh cohort beside it. Memory admission still chooses that cohort's rung.

The replay prepared all three modes and saw each select `fresh_process` with the measured worker count. The upgrade check renders each previous pin with the routine discovery path, so pins installed earlier still verify against their own bytes.
