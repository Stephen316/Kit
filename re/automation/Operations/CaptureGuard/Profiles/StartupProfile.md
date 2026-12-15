# Capture startup profile procedure

## Purpose

Prepare a reversible Marketplace startup change for a dedicated Windows capture account.
The current `D:\Cg27A\HostParallel3.json` names the operator's profile in `USERPROFILE`, `APPDATA`, and `LOCALAPPDATA`.
The launcher uses `CreateProcessW` with the current token.
Changing environment directories does not redirect HKCU.
This host therefore shares the interactive registry and cannot safely receive the requested profile change without migration.

This source implements preparation and preflight, not automatic account creation, sign-in, license migration, or deployment.
Provision and initialize a separate licensed capture account through the operator's normal account procedure.
The capture account must have a loaded user hive and its profile directories must exist.
Run the later capture guard and its workers in that account's session.
Changing `native_environment` alone is insufficient.

## Before application

- Obtain the independent P1/P2 bundle review requested by the operator
- Schedule and verify an operator-owned drained window; preserve all stop ownership and the detached refill watcher
- Keep `operator_hold.no_canary` enforced; this procedure does not authorize a canary
- Review the dedicated capture SID, interactive SID, prepared receipt hash, all host hashes, and the licensed account setup
- Rebuild and seal the source-pinned deployment bundle to include the profile module and updated host consumers
- Preserve the original ladder's host records and guard rollback bundle

No command below was applied to a live capture profile during implementation.
All examples use operator-selected paths and identities.

## Prepare as the interactive account

Use the reviewed checkout's absolute path and Python environment.
In PowerShell, set `$captureSid` to the dedicated account's SID and `$interactiveSid` to the interactive owner's SID.
`prepare` verifies that the current token is the interactive owner and that both SIDs differ.
Supply every rung host that must migrate using repeated `--host` arguments.

```powershell
& $python -B $checkout/re/automation/Operations/CaptureGuard/Profiles/CaptureProfile.py prepare --directory $bundle --capture-sid $captureSid --interactive-sid $interactiveSid --host $oneWorker --host $threeWorkers --host $fiveWorkers --host $sevenWorkers
```

Expected result: a new directory containing original host backups, candidate hosts, and `ProfileReceipt.json`.
Keep the returned receipt SHA-256 as `$receiptSha` after review.
Preparation reads the target account's loaded hive and does not change it.
The generated hosts retain the original executable, interop, scheduling, and concurrency settings.
They change the three profile directories and add `capture_startup_profile` with the two account SIDs and disabled CLSID.
Inputs and their original paths remain unchanged.

## Apply as the capture account

After the reviewed drained boundary, run the following commands in the dedicated capture account's session.
The tool refuses any account that differs from the recorded capture SID.
It refuses a changed receipt, changed host backup, changed candidate, unexpected registry value, or running SOLIDWORKS process.

```powershell
& $python -B $checkout/re/automation/Operations/CaptureGuard/Profiles/CaptureProfile.py apply --directory $bundle --receipt-sha256 $receiptSha
& $python -B $checkout/re/automation/Operations/CaptureGuard/Profiles/CaptureProfile.py verify --directory $bundle --receipt-sha256 $receiptSha
```

The only registry mutation is the default `REG_DWORD` at:

```text
HKCU\Software\SolidWorks\AddInsStartup\{219180B0-7183-4FE2-B167-4E2BFE534004}
```

The value becomes `0` in the capture account only.
The module does not remove COM registration, disable licensing, or unload a running add-in.
Select the candidate host records only through the reviewed guard boundary installation process.
Recompute and review their content-addressed ladder records; never replace the old host bytes at their existing paths.
Native launch checks require the capture token, matching profile directories, and a disabled Marketplace startup value.

## Exact restoration

1. Schedule another operator-owned drained window and retain the same receipt and backups.
2. In the dedicated capture account's session, run:

   ```powershell
   & $python -B $checkout/re/automation/Operations/CaptureGuard/Profiles/CaptureProfile.py restore --directory $bundle --receipt-sha256 $receiptSha
   ```

3. Expect the original DWORD, missing default value, or missing key to be restored exactly.
4. If the key was originally absent, unrelated new values or subkeys block removal.
5. Restore each original host selection using `hosts[].original_path` and `hosts[].original_sha256` from the receipt.
6. If the original file is unavailable, restore `hosts[].backup` only after verifying its recorded SHA-256.
7. Resume only through the operator's existing reviewed boundary procedure.

The tool records an append-only action receipt after apply or restore.
It never changes an active host pointer or starts, stops, kills, or adopts a capture process.
If the startup value differs from both recorded states, investigate the concurrent change before trying again.
Do not overwrite that value or edit the receipt to accept it.

## Retained evidence

Read-only inspection found the registered Marketplace CLSID above and title `3DEXPERIENCE Marketplace`.
No evidence justified disabling another startup add-in.
The following archives live under the operator's local `SolidWorks\CXPA` directory; raw vendor archives were not redistributed.

| Archive                          | SHA-256                                                            | Observed Marketplace load                                                                       |
| -------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------- |
| `20261214125227_34.4.1.1011.zip` | `3ae0a6f0ce1811d44cf6c471ea7604dff6c3413ae2b458aba4d2cf4eff92cf4f` | 6.86 seconds, no user login                                                                     |
| `20261214125657_34.4.1.1011.zip` | `d830e2e2beed40117a36deb2a9426e249ca52e9e3b2008760d6a3283f6559bb4` | 7.22 seconds, no user login                                                                     |
| `20261214125712_34.4.1.1011.zip` | `831fc38c29a4f4dd370231334ef1b0628baf763088ae6ed214ece5bfcbe05471` | Unhandled startup stack, `sldappu` offsets `003F1017` and `00685E61`, help-menu licensing setup |
| `20261214131439_34.4.1.1011.zip` | `49c758e7c7c8b56f27561dea2067826353356b34a1a9f7a787d8e33da471529e` | Same unhandled startup frames                                                                   |

Run21 lifetime `first-g_9b_p0a` has SHA-256 `622aaec9898ae1358ab734405539fef8d4c1994cf5da65dc08b2c1a138cd070f`.
It records an unexpected pre-attachment code-0 exit and a later successful same-manifest/phase retry `first-lpw7e0q7`.
It is not a WER-bound crash and remains described as a startup exit.
The future retry policy can use the actual lifetime outcome without inventing a signature.

The vendor documents [startup add-in selection](https://help.solidworks.com/2021/english/SolidWorks/sldworks/t_add_ins.htm?format=P&value=).
The registry scope and CLSID were checked against this installation.
Changing the setting does not prove that the built-in licensing startup crash is prevented.

## Policy and offline verification

Future observations use `single_successful_startup_retry`, requiring exactly two same-job lifetime records and a distinct successful native process.
They do not require WER or CXPA evidence.
The repeat window is 600 seconds between observed startup exit end times, across jobs, schedules, and persisted observations.
The second observed exit inside that window remains qualifying even when both individual retries succeed.
When multiple exits already exist in one observed schedule, they are counted together.
Historical signature-based reclassification is unchanged; old fallback entries are not automatically forgiven.
No policy loosening grants an immediate rung rise.

Run the shared-suite wrappers through the existing complete-suite planner and shard path.
The profile wrapper is Windows-only and does not launch SOLIDWORKS.
The machine-specific installer replay below copies only fixed installation inputs and retained stage evidence.
Its offline mode avoids live recovery-state enumeration and never opens live `Status.json` or `State\StageAdmission.json`.

```powershell
& $python -B $checkout/re/automation/Operations/CaptureGuard/Boundary/ReplayKnownRecoveryDefault.py --offline-upgrade-only --receipt $unusedReceipt
```

The recorded [offline receipt](../Boundary/PreparationEvidence/StartupRetryUpgradeReceipt.json) covers all three predecessor installs and restoration.
Successful profile mutation and native crash prevention remain unverified until the operator's later authorized window.
