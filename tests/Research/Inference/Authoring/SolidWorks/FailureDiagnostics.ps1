# SPDX-License-Identifier: MIT
$ErrorActionPreference = 'Stop'
& $env:KIT_COMPILE_SCRIPT -CasePath $env:KIT_COMPILE_CASE -OutputDirectory $env:KIT_COMPILE_OUTPUT -ExecutablePath $env:KIT_COMPILE_EXECUTABLE -InteropAssembly $env:KIT_COMPILE_INTEROP -Phase first -CompileOnly
$Type = [SolidWorksCapture]
$Flags = [Reflection.BindingFlags]'Instance,NonPublic'
$Capture = [Runtime.Serialization.FormatterServices]::GetUninitializedObject($Type)
$Type.GetField('output', $Flags).SetValue($Capture, $env:KIT_COMPILE_OUTPUT)
$Type.GetField('StageProcessId', $Flags).SetValue($Capture, 4242)
$Type.GetField('StageName', $Flags).SetValue($Capture, 'baseline_authoring')
$Type.GetField('StageTimings', $Flags).SetValue($Capture, [Collections.Generic.List[object]]::new())
$Type.GetField('StageClock', $Flags).SetValue($Capture, [Diagnostics.Stopwatch]::StartNew())
$Failure = [InvalidOperationException]::new('primary author failure')
$Failure.Data['revolution_probe'] = '{"boss_created":true}'
$Restore = [Action]{ throw 'secondary restoration failure' }
$Method = $Type.GetMethod('FinishConfiguredStages', $Flags)
$null = [IO.Directory]::CreateDirectory($env:KIT_COMPILE_OUTPUT)
$Method.Invoke($Capture, @('first', $false, $Failure, $Restore))
if (-not $Failure.Data.Contains('preference_restore_failure')) { throw 'Cleanup failure was lost' }
$Receipt = Get-Content -LiteralPath (Join-Path $env:KIT_COMPILE_OUTPUT 'first-timings.json') -Raw | ConvertFrom-Json
if ($Receipt.completed -or $Receipt.pid -ne 4242 -or $Receipt.failed_stage -cne 'baseline_authoring' -or
    $Receipt.failure -notlike '*primary author failure*' -or $Receipt.stages.Count -ne 1 -or
    $Receipt.revolution_probe -cne '{"boss_created":true}') { throw 'Failure receipt changed' }
$Missing = Join-Path $env:KIT_COMPILE_OUTPUT 'missing/receipt'
$Type.GetField('output', $Flags).SetValue($Capture, $Missing)
$Method.Invoke($Capture, @('first', $false, $Failure, $Restore))
if (-not $Failure.Data.Contains('timing_failure')) { throw 'Timing write failure was lost' }
try {
    $Method.Invoke($Capture, @('first', $true, $null, $Restore))
    throw 'Successful work masked a timing failure'
} catch {
    if ($_.Exception.GetBaseException() -isnot [IO.DirectoryNotFoundException]) { throw }
    if (-not $_.Exception.GetBaseException().Data.Contains('preference_restore_failure')) { throw 'Publication failure lost cleanup evidence' }
}
Write-Output 'compiled diagnostics retained the primary failure without a native application'
