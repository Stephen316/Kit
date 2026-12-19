param([string]$InteropAssembly)
$ErrorActionPreference='Stop'
if (-not $InteropAssembly) {
    $Clsid=(Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application\CLSID').GetValue('')
    $Executable=(Get-Item ('Registry::HKEY_CLASSES_ROOT\CLSID\'+$Clsid+'\LocalServer32')).GetValue('').Trim('"')
    $InteropAssembly=Join-Path (Split-Path $Executable) 'api/redist/SolidWorks.Interop.sldworks.dll'
}
$Interop=Get-Item -LiteralPath $InteropAssembly
$Catalogue=Join-Path $PSScriptRoot 'Catalogue/SolidWorks'
$WebExtensions=Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'System.Web.Extensions.dll'
Add-Type -Path (Join-Path $Catalogue 'AttachDiagnostics.cs') -ReferencedAssemblies @('System.Core.dll',$WebExtensions)
Add-Type -Path $Interop.FullName
$Constants=Join-Path (Split-Path $Interop.FullName) 'SolidWorks.Interop.swconst.dll'; Add-Type -Path $Constants
$ProgramSources=@(Get-ChildItem -LiteralPath (Join-Path $Catalogue 'Programs') -Filter '*.cs' -File -Recurse | Sort-Object FullName | ForEach-Object FullName)
Add-Type -Path (@((Join-Path $PSScriptRoot 'SolidWorksAuthoring/SolidWorksCapture.cs'),(Join-Path $Catalogue 'ConfiguredCapture.cs'),(Join-Path $Catalogue 'SolidOwner.cs')) + $ProgramSources + @((Join-Path $Catalogue 'Reference/ReferenceBuild.cs'),(Join-Path $Catalogue 'Reference/ReferenceRead.cs'))) -ReferencedAssemblies @($Interop.FullName,$Constants,'System.Core.dll','System.Numerics.dll',$WebExtensions)
'compiled'
