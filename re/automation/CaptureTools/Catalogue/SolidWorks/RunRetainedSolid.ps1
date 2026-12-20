# SPDX-License-Identifier: MIT
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string]$CasePath,
    [Parameter(Mandatory)] [string]$OutputDirectory,
    [Parameter(Mandatory)] [string]$SessionDirectory,
    [Parameter(Mandatory)] [string]$InteropAssembly,
    [Parameter(Mandatory)] [string]$ExecutablePath,
    [Parameter(Mandatory)] [int]$OwnedPid,
    [Parameter(Mandatory)] [long]$OwnedCreated,
    [Parameter(Mandatory)] [string]$Nonce,
    [Parameter(Mandatory)] [string]$Campaign,
    [Parameter(Mandatory)] [ValidateSet('first','second')] [string]$Phase
)
$ErrorActionPreference='Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop' -or -not [Environment]::Is64BitProcess -or
    [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') { throw 'Use 64-bit Windows PowerShell STA' }
$Repository=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../../../..')).Path
$Executable=Get-Item -LiteralPath $ExecutablePath
$Interop=Get-Item -LiteralPath $InteropAssembly
$Native=Get-Process -Id $OwnedPid
if ($Native.HasExited -or $Native.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $OwnedCreated) { throw "Owned application lifetime changed" }
$WebExtensions=Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'System.Web.Extensions.dll'
Add-Type -Path (Join-Path $PSScriptRoot 'AttachDiagnostics.cs') -ReferencedAssemblies @('System.Core.dll',$WebExtensions)
Add-Type -Path $Interop.FullName
$Constants=Join-Path (Split-Path $Interop.FullName) 'SolidWorks.Interop.swconst.dll'; Add-Type -Path $Constants
$ProgramSources=@(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'Programs') -Filter '*.cs' -File -Recurse | Sort-Object FullName | ForEach-Object FullName)
Add-Type -Path (@((Join-Path $PSScriptRoot '../../SolidWorksAuthoring/SolidWorksCapture.cs'),
    (Join-Path $PSScriptRoot 'ConfiguredCapture.cs'),(Join-Path $PSScriptRoot 'SolidOwner.cs')) + $ProgramSources + @((Join-Path $PSScriptRoot 'Reference/ReferenceBuild.cs'), (Join-Path $PSScriptRoot 'Reference/ReferenceRead.cs'))) -ReferencedAssemblies @($Interop.FullName,$Constants,'System.Core.dll','System.Numerics.dll',$WebExtensions)
$Application=$null
try {
    if ($Native.HasExited -or $Native.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $OwnedCreated) { throw "Owned application lifetime changed before attachment" }
    $AttachWatch=[AttachDiagnostics]::new($Native,(Join-Path $SessionDirectory 'AttachDiagnostics.jsonl'),$Nonce,$Phase)
    $Application=[SolidOwner]::AttachOwned($Native,$Executable.FullName,120,$AttachWatch.Callback)
    if ($Native.HasExited -or $Native.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $OwnedCreated) { throw "Owned application lifetime changed after attachment" }
    $Attached=@{ pid=$OwnedPid; nonce=$Nonce; created=$Native.StartTime.ToUniversalTime().ToFileTimeUtc() }
    $MarkerPath=Join-Path $SessionDirectory 'Attached.json'
    $PendingMarker=Join-Path $SessionDirectory ([IO.Path]::GetRandomFileName())
    try {
        [IO.File]::WriteAllText($PendingMarker,($Attached | ConvertTo-Json -Compress),[Text.UTF8Encoding]::new($false))
        [IO.File]::Move($PendingMarker,$MarkerPath)
    } finally {
        [IO.File]::Delete($PendingMarker)
    }
    try {
        $Result=[SolidWorksCapture]::RunRetainedBatch($Application,$Repository,$OutputDirectory,$CasePath,$Phase,$Campaign,$SessionDirectory)
    } catch {
        $Failure=$_.Exception
        try {
            $Messages=@($Failure.ToString())
            while ($null -ne $Failure) {
                if ($Failure -is [AggregateException]) {
                    foreach ($Cause in $Failure.Flatten().InnerExceptions) { $Messages+=$Cause.ToString() }
                    break
                }
                $Failure=$Failure.InnerException
            }
            $Detail=[Text.Encoding]::UTF8.GetBytes(($Messages -join [Environment]::NewLine))
            $Stream=[IO.File]::Open((Join-Path $SessionDirectory 'WorkerFailure.txt'),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write)
            try { $Stream.Write($Detail,0,$Detail.Length) } finally { $Stream.Dispose() }
        } catch {}
        throw
    }
    $Result['nonce']=$Nonce
    [IO.File]::WriteAllText((Join-Path $SessionDirectory 'Native.json'),($Result | ConvertTo-Json -Depth 20 -Compress),[Text.UTF8Encoding]::new($false))
} finally {
    if ($null -ne $Application) { [Runtime.InteropServices.Marshal]::FinalReleaseComObject($Application) | Out-Null }
    $Native.Dispose()
}
