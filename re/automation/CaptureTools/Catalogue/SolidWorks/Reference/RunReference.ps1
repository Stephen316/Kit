# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string]$CasePath,
    [Parameter(Mandatory)] [string]$OutputDirectory,
    [Parameter(Mandatory)] [string]$InteropAssembly,
    [Parameter(Mandatory)] [string]$ExecutablePath,
    [Parameter(Mandatory)] [ValidateSet('first', 'second', 'third')] [string]$Phase,
    [switch]$CompileOnly,
    [switch]$ObserveLifetime
)

$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop' -or -not [Environment]::Is64BitProcess -or
    [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'Use 64 bit Windows PowerShell 5.1 in STA mode.'
}
$Repository = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../../../..')).Path
$Executable = Get-Item -LiteralPath $ExecutablePath
$Interop = Get-Item -LiteralPath $InteropAssembly
if ($Executable.Name -ine 'SLDWORKS.exe' -or $Interop.Name -ine 'SolidWorks.Interop.sldworks.dll') {
    throw 'Select the registered SOLIDWORKS executable and matching interop assembly.'
}
$Registration = (Get-Item -LiteralPath 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application\CLSID').GetValue('')
$Registered = (Get-Item -LiteralPath "Registry::HKEY_CLASSES_ROOT\CLSID\$Registration\LocalServer32").GetValue('')
if ($Executable.FullName -ine (Get-Item -LiteralPath $Registered).FullName -or
    $Executable.VersionInfo.FileVersion -cne $Interop.VersionInfo.FileVersion) {
    throw 'The native executable and interop must match the exact registered build.'
}
$CaseFile = (Get-Item -LiteralPath $CasePath).FullName
$Destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if ($Destination -ieq $Repository -or
    $Destination.StartsWith($Repository + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Candidate outputs must be outside the source checkout.'
}
$SourceReceipt = Get-Item -LiteralPath (Join-Path $Destination 'SourceReceipt.json')
$ReceiptPin = (Get-FileHash -LiteralPath $SourceReceipt.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
$SourceIdentity = Get-Content -LiteralPath $SourceReceipt.FullName -Raw | ConvertFrom-Json
if ($SourceIdentity.schema_version -ne 1 -or $SourceIdentity.source_revision -cnotmatch '^[0-9a-f]{40}$' -or
    (Get-FileHash -LiteralPath $CaseFile -Algorithm SHA256).Hash.ToLowerInvariant() -cne $SourceIdentity.manifest_sha256) {
    throw 'The reference manifest differs from its source receipt.'
}
function Test-ReferenceSource {
    foreach ($Pin in $SourceIdentity.source_pins) {
        if ($Pin.path -cmatch '(^/|\\|(^|/)\.\.(/|$)|:)' -or $Pin.sha256 -cnotmatch '^[0-9a-f]{64}$') {
            throw 'Invalid source receipt path or digest.'
        }
        $Source = Get-Item -LiteralPath (Join-Path $Repository $Pin.path)
        if ($Source.PSIsContainer -or ($Source.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            $Source.Length -ne $Pin.size_bytes -or
            (Get-FileHash -LiteralPath $Source.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Pin.sha256) {
            throw ('Source changed after reference preparation: ' + $Pin.path)
        }
    }
    if ((Get-FileHash -LiteralPath $SourceReceipt.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -cne $ReceiptPin -or
        (Get-FileHash -LiteralPath $CaseFile -Algorithm SHA256).Hash.ToLowerInvariant() -cne $SourceIdentity.manifest_sha256) {
        throw 'Reference receipt or manifest changed during execution.'
    }
}
Test-ReferenceSource
$Catalogue = Join-Path $Repository 're/automation/CaptureTools/Catalogue/SolidWorks'
$WebExtensions = Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'System.Web.Extensions.dll'
Add-Type -Path $Interop.FullName
$Constants=Join-Path (Split-Path $Interop.FullName) 'SolidWorks.Interop.swconst.dll'; Add-Type -Path $Constants
$Programs = @(Get-ChildItem -LiteralPath (Join-Path $Catalogue 'Programs') -Filter '*.cs' -File -Recurse | Sort-Object FullName | ForEach-Object FullName)
$Collectors = @(Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.cs' -File | Sort-Object FullName | ForEach-Object FullName)
$CompiledSources = @((Join-Path $Repository 're/automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs'),
    (Join-Path $Catalogue 'ConfiguredCapture.cs'), (Join-Path $Catalogue 'SolidOwner.cs')) + $Programs + $Collectors
foreach ($CompiledPath in $CompiledSources) {
    $Relative = $CompiledPath.Substring($Repository.Length + 1).Replace('\', '/')
    if (@($SourceIdentity.source_pins | Where-Object { $_.path -ceq $Relative }).Count -ne 1) {
        throw ('Native compile source is absent or ambiguous in receipt: ' + $Relative)
    }
}
Add-Type -Path $CompiledSources -ReferencedAssemblies @($Interop.FullName,$Constants, 'System.Core.dll','System.Numerics.dll', $WebExtensions)
[SolidWorksCapture]::CheckReferenceManifest($CaseFile)
Test-ReferenceSource
if ($CompileOnly) { Write-Output 'Compiled trusted reference collector without starting a CAD application'; return }
$LifetimeSettingsPath = $null
$LifetimeSettingsHash = $null
$LifetimeSettingsUnchanged = $null
$LifetimeFailure = $null
$LifetimeSamples = [Collections.Generic.List[object]]::new()
$LifetimeOrigin = $null
$LifetimeOriginTimestamp = 0L
$LifetimeWaitElapsed = $null
$LifetimeIdentityFailed = $false
$LifetimeSchedule = @(0, 5, 10, 20, 30, 45, 60, 90, 120, 150, 180)
function Get-LifetimeError($Exception) {
    $Algorithm = [Security.Cryptography.SHA256]::Create()
    try { $Hash = [BitConverter]::ToString($Algorithm.ComputeHash([Text.Encoding]::UTF8.GetBytes($Exception.Message))).Replace('-', '').ToLowerInvariant() }
    finally { $Algorithm.Dispose() }
    return [ordered]@{ known = $false; error_type = $Exception.GetType().Name; hresult = $Exception.HResult; message_sha256 = $Hash }
}
if ($ObserveLifetime) {
    $LifetimeSettingsPath = Join-Path $Destination ($Phase + '-lifetime-settings.json')
    $LifetimeSettings = [ordered]@{
        schema_version = 1; phase = $Phase; observe_lifetime = $true; exit_wait_seconds = 180
        nominal_sample_seconds = $LifetimeSchedule; maximum_windows = 256; maximum_depth = 8
        maximum_enumeration_visits = 8192; maximum_caption_utf16 = 4096
        source_revision = $SourceIdentity.source_revision; source_receipt_sha256 = $ReceiptPin; manifest_sha256 = $SourceIdentity.manifest_sha256
    }
    $SettingsBytes = [Text.UTF8Encoding]::new($false).GetBytes(($LifetimeSettings | ConvertTo-Json -Depth 8 -Compress) + [Environment]::NewLine)
    $SettingsStream = [IO.File]::Open($LifetimeSettingsPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $SettingsStream.Write($SettingsBytes, 0, $SettingsBytes.Length); $SettingsStream.Flush($true) } finally { $SettingsStream.Dispose() }
    $LifetimeSettingsHash = (Get-FileHash -LiteralPath $LifetimeSettingsPath -Algorithm SHA256).Hash.ToLowerInvariant()
}
$Mutex = [Threading.Mutex]::new($false, 'Local\KitResearchControllerOracle')
$Acquired = $false
$Native = $null
$ExitObserved = $false
$ForcedCleanup = $false
$FinalizerWaitCompleted = $false
$FinalizerFailure = $null
$Failure = $null
$UnrelatedBefore = @()
$UnrelatedAfter = @()
$InventoryUnchanged = $false
try {
    try { $Acquired = $Mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $Acquired = $true }
    if (-not $Acquired) { throw 'The shared SOLIDWORKS oracle is owned by another operation.' }
    $UnrelatedBefore = @(Get-Process -Name SLDWORKS -ErrorAction SilentlyContinue | Sort-Object Id | ForEach-Object {
        [ordered]@{ pid = $_.Id; created = $_.StartTime.ToUniversalTime().ToFileTimeUtc() }
    })
    $Native = Start-Process -FilePath $Executable.FullName -WorkingDirectory $Executable.DirectoryName -WindowStyle Hidden -PassThru
    $Created = $Native.StartTime.ToUniversalTime().ToFileTimeUtc()
    if ($Native.HasExited -or @($UnrelatedBefore | Where-Object { $_.pid -eq $Native.Id }).Count -ne 0 -or
        $Native.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $Created) { throw 'The native process identity changed before entry.' }
    [ReferenceOwner]::Run($Native, $Executable.FullName, $Repository, $Destination, $CaseFile, $Phase, [bool]$ObserveLifetime, $LifetimeSettingsHash)
} catch { $Failure = $_ } finally {
    if ($null -ne $Native) {
        try {
            [GC]::Collect()
            [GC]::WaitForPendingFinalizers()
            [GC]::Collect()
            [GC]::WaitForPendingFinalizers()
            $FinalizerWaitCompleted = $true
        } catch {
            $FinalizerFailure = $_.Exception.ToString()
            if ($null -eq $Failure) { $Failure = $_ }
        }
        if ($ObserveLifetime) {
            $LifetimeOriginTimestamp = [ReferenceOwner]::LastExitRequestTimestamp
            $LifetimeOrigin = 'exit_request'
            if ($LifetimeOriginTimestamp -le 0) {
                $LifetimeOriginTimestamp = [Diagnostics.Stopwatch]::GetTimestamp()
                $LifetimeOrigin = 'phase_return_without_exit_request'
            }
            try {
                foreach ($Nominal in $LifetimeSchedule) {
                    $Elapsed = ([Diagnostics.Stopwatch]::GetTimestamp() - $LifetimeOriginTimestamp) / [double][Diagnostics.Stopwatch]::Frequency
                    $Remaining = [Math]::Max(0, [Math]::Min(180 - $Elapsed, $Nominal - $Elapsed))
                    if ($Remaining -gt 0) { $ExitObserved = $Native.WaitForExit([int][Math]::Floor($Remaining * 1000)) }
                    else { $ExitObserved = $Native.WaitForExit(0) }
                    $Snapshot = [ReferenceOwner]::ObserveWindows($Native, $Executable.FullName, $Created, [Diagnostics.Process]::GetCurrentProcess().SessionId)
                    $Elapsed = ([Diagnostics.Stopwatch]::GetTimestamp() - $LifetimeOriginTimestamp) / [double][Diagnostics.Stopwatch]::Frequency
                    $LifetimeSamples.Add([ordered]@{ nominal_seconds = $Nominal; elapsed_seconds = $Elapsed; owned_process_exit_observed = $ExitObserved; observation = $Snapshot })
                    if ($Snapshot['status'] -eq 'identity_failed') {
                        $LifetimeIdentityFailed = $true
                        throw 'The owned lifetime observation identity changed.'
                    }
                    if ($Snapshot['status'] -eq 'observation_failed') { throw 'The owned lifetime observation was incomplete.' }
                    if ($ExitObserved) { break }
                }
            } catch {
                $LifetimeFailure = Get-LifetimeError $_.Exception
                if ($null -eq $Failure) { $Failure = $_ }
            }
            $LifetimeWaitElapsed = ([Diagnostics.Stopwatch]::GetTimestamp() - $LifetimeOriginTimestamp) / [double][Diagnostics.Stopwatch]::Frequency
            $ExitObserved = $Native.WaitForExit(0)
        } else {
            $ExitObserved = $Native.WaitForExit(30000)
        }
        if (-not $ExitObserved -and -not $LifetimeIdentityFailed -and $Native.StartTime.ToUniversalTime().ToFileTimeUtc() -eq $Created) {
            $Native.Kill()
            $ForcedCleanup = $Native.WaitForExit(10000)
        }
        $ProcessId = $Native.Id
        $Native.Dispose()
        $UnrelatedAfter = @(Get-Process -Name SLDWORKS -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $ProcessId } | Sort-Object Id | ForEach-Object {
            [ordered]@{ pid = $_.Id; created = $_.StartTime.ToUniversalTime().ToFileTimeUtc() }
        })
        $InventoryUnchanged = (ConvertTo-Json -InputObject @($UnrelatedBefore) -Compress) -ceq (ConvertTo-Json -InputObject @($UnrelatedAfter) -Compress)
        if (-not (Test-Path -LiteralPath $Destination)) { [IO.Directory]::CreateDirectory($Destination) | Out-Null }
        $OwnerPath = Join-Path $Destination ($Phase + '-owner.json')
        $Owner = [ordered]@{ phase = $Phase; pid = $ProcessId; created = $Created; owned_process_exit_observed = $ExitObserved; forced_owned_cleanup = $ForcedCleanup; finalizer_wait_completed = $FinalizerWaitCompleted; finalizer_failure = $FinalizerFailure; source_revision = $SourceIdentity.source_revision; source_receipt_sha256 = $ReceiptPin; manifest_sha256 = $SourceIdentity.manifest_sha256; unrelated_processes_before = @($UnrelatedBefore); unrelated_processes_after = @($UnrelatedAfter); unrelated_processes_unchanged = $InventoryUnchanged }
        if ($ObserveLifetime) {
            try {
                $SettingsFile = Get-Item -LiteralPath $LifetimeSettingsPath
                $LifetimeSettingsUnchanged = -not ($SettingsFile.Attributes -band [IO.FileAttributes]::ReparsePoint) -and
                    $SettingsFile.Length -le 16384 -and
                    (Get-FileHash -LiteralPath $LifetimeSettingsPath -Algorithm SHA256).Hash.ToLowerInvariant() -ceq $LifetimeSettingsHash
                if (-not $LifetimeSettingsUnchanged) { throw 'Lifetime settings changed during execution.' }
            } catch {
                $LifetimeSettingsUnchanged = $false
                if ($null -eq $LifetimeFailure) { $LifetimeFailure = Get-LifetimeError $_.Exception }
                if ($null -eq $Failure) { $Failure = $_ }
            }
            $Owner['lifetime_observation'] = [ordered]@{
                enabled = $true; settings_sha256 = $LifetimeSettingsHash; settings_unchanged = $LifetimeSettingsUnchanged
                exit_wait_limit_seconds = 180; elapsed_origin = $LifetimeOrigin; origin_timestamp = $LifetimeOriginTimestamp
                monotonic_frequency = [Diagnostics.Stopwatch]::Frequency; elapsed_before_cleanup_seconds = $LifetimeWaitElapsed
                samples = @($LifetimeSamples.ToArray()); failure = $LifetimeFailure; identity_failed = $LifetimeIdentityFailed
            }
        }
        $OwnerBytes = [Text.UTF8Encoding]::new($false).GetBytes(($Owner | ConvertTo-Json -Depth 16 -Compress) + [Environment]::NewLine)
        $Stream = [IO.File]::Open($OwnerPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try { $Stream.Write($OwnerBytes, 0, $OwnerBytes.Length); $Stream.Flush($true) } finally { $Stream.Dispose() }
    }
    if ($Acquired) { $Mutex.ReleaseMutex() }
    $Mutex.Dispose()
}
if ($null -ne $Failure) { throw $Failure }
if (-not $ExitObserved) { throw 'The owned candidate application did not exit normally.' }
if (-not $InventoryUnchanged) { throw 'The unrelated native process inventory changed during reference capture.' }

Test-ReferenceSource
