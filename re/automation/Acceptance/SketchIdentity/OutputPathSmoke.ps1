param([Parameter(Mandatory)][string]$Directory)
$ErrorActionPreference='Stop'
$root = (Get-Item -LiteralPath $Directory).FullName
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
Add-Type -Path (Join-Path $repo 're/automation/CaptureTools/Catalogue/SolidWorks/Programs/SketchOutputPaths.cs')
foreach ($name in @('SketchIdentity.json','CreationOrderA.SLDPRT','CreationOrderB.SLDPRT')) {
    $path = [SketchOutputPaths]::Child($root,$name)
    [IO.File]::WriteAllText($path,'boundary')
    if ([IO.File]::ReadAllText($path) -ne 'boundary') { throw 'healthy output mismatch' }
}
foreach ($name in @('..','../outside','..\outside','C:\outside','/outside','nested\file','bad.','bad ')) {
    $rejected = $false
    try { [void][SketchOutputPaths]::Child($root,$name) } catch [System.Management.Automation.MethodInvocationException] { $rejected = $true }
    if (-not $rejected) { throw "invalid child accepted: $name" }
}
foreach ($badRoot in @('relative','C:relative','\root-relative')) {
    $rejected = $false
    try { [void][SketchOutputPaths]::Child($badRoot,'file') } catch [System.Management.Automation.MethodInvocationException] { $rejected = $true }
    if (-not $rejected) { throw "relative root accepted: $badRoot" }
}
$target = Join-Path $root 'target'
$link = Join-Path $root 'junction'
[IO.Directory]::CreateDirectory($target) | Out-Null
New-Item -ItemType Junction -Path $link -Target $target | Out-Null
try {
    $rejected = $false
    try { [void][SketchOutputPaths]::Child($link,'file') } catch [System.Management.Automation.MethodInvocationException] { $rejected = $true }
    if (-not $rejected) { throw 'junction root accepted' }
} finally { [IO.Directory]::Delete($link) }
Write-Output 'passed 3 real file writes and 12 invalid path refusals'
