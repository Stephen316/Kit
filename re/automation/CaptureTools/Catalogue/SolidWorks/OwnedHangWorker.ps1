# SPDX-License-Identifier: MIT
[CmdletBinding()]
param(
    [string]$CasePath,
    [string]$OutputDirectory,
    [string]$SessionDirectory,
    [string]$InteropAssembly,
    [string]$ExecutablePath,
    [int]$OwnedPid,
    [long]$OwnedCreated,
    [string]$Campaign,
    [string]$Nonce,
    [string]$Phase
)
$ErrorActionPreference='Stop'
if (Test-Path -LiteralPath (Join-Path $OutputDirectory "Unregistered-$OwnedPid")) {
    Start-Sleep -Seconds 40
    throw "Owned SOLIDWORKS automation unavailable owned_rot=575 rejected_calls=0 process_exited=False"
}
$Attached=@{ pid=$OwnedPid; nonce=$Nonce; created=$OwnedCreated }
$MarkerPath=Join-Path $SessionDirectory 'Attached.json'
$PendingMarker=Join-Path $SessionDirectory ([IO.Path]::GetRandomFileName())
try {
    [IO.File]::WriteAllText($PendingMarker,($Attached | ConvertTo-Json -Compress),[Text.UTF8Encoding]::new($false))
    [IO.File]::Move($PendingMarker,$MarkerPath)
} finally {
    [IO.File]::Delete($PendingMarker)
}
if (Test-Path -LiteralPath (Join-Path $OutputDirectory "Slow-$OwnedPid")) {
    $Deadline=[DateTime]::UtcNow.AddSeconds(40)
    while (-not (Test-Path -LiteralPath (Join-Path $OutputDirectory "Healthy-$OwnedPid"))) {
        if ([DateTime]::UtcNow -gt $Deadline) { throw 'Long build observation timed out' }
        Start-Sleep -Milliseconds 100
    }
}
if (-not (Test-Path -LiteralPath (Join-Path $OutputDirectory "Healthy-$OwnedPid"))) {
    Start-Sleep -Seconds 300
    exit 3
}
foreach ($Row in (Get-Content -Raw -LiteralPath $CasePath | ConvertFrom-Json).cases) {
    $Recipe=(Get-Content -Raw -LiteralPath $Row.configuration | ConvertFrom-Json).recipe
    $Directory=Join-Path $Row.output $Recipe
    New-Item -ItemType Directory -Force -Path $Directory | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $Directory "$Recipe-solidworks-baseline-a.SLDPRT"),[Text.Encoding]::ASCII.GetBytes('probe'))
    [IO.File]::WriteAllText((Join-Path $Directory 'first.json'),'{}')
}
$Native=@{ pid=$OwnedPid; nonce=$Nonce; documents_at_stop=0; retained_documents=@() }
[IO.File]::WriteAllText((Join-Path $SessionDirectory 'Native.json'),($Native | ConvertTo-Json -Compress),[Text.UTF8Encoding]::new($false))
