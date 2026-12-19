# SPDX-License-Identifier: MIT
[CmdletBinding()]
param(
 [Parameter(Mandatory)][ValidateSet('Compile','Write','Hold')][string]$Mode,
 [Parameter(Mandatory)][string]$Directory,
 [string]$SourceRoot,
 [int]$Producer=0,
 [int]$Count=80,
 [switch]$PrimaryFailure,
 [switch]$PrimaryCleanupFailure,
 [switch]$CleanupFailure
)
$ErrorActionPreference='Stop'
$Directory=(Resolve-Path -LiteralPath $Directory).Path
$Assembly=Join-Path $Directory 'Capture.dll'
$InteropPath=(Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application\CLSID').GetValue('')
$Executable=(Get-Item ('Registry::HKEY_CLASSES_ROOT\CLSID\'+$InteropPath+'\LocalServer32')).GetValue('')
$Interop=Join-Path (Split-Path $Executable.Trim('"')) 'api/redist/SolidWorks.Interop.sldworks.dll'
if ($Mode -eq 'Compile') {
 $Author=Join-Path $SourceRoot 're/automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs'
 $Catalogue=Join-Path $SourceRoot 're/automation/CaptureTools/Catalogue/SolidWorks'
 $Programs=@(Get-ChildItem (Join-Path $Catalogue Programs) -Recurse -Filter '*.cs' -File|Sort-Object FullName|ForEach-Object FullName)
 $Web=Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'System.Web.Extensions.dll'
 Add-Type -Path $Interop
 $Constants=Join-Path (Split-Path $Interop) 'SolidWorks.Interop.swconst.dll'; Add-Type -Path $Constants
 Add-Type -Path (@($Author,(Join-Path $Catalogue ConfiguredCapture.cs),(Join-Path $Catalogue SolidOwner.cs))+$Programs) -ReferencedAssemblies @($Interop,$Constants,'System.Core.dll','System.Numerics.dll',$Web) -OutputAssembly $Assembly
 exit 0
}
if ($Mode -eq 'Hold') {
 $Stream=[IO.File]::Open((Join-Path $Directory 'open-attempts.jsonl'),[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
 try {
  [IO.File]::WriteAllText((Join-Path $Directory 'Held'), 'ready')
  $Clock=[Diagnostics.Stopwatch]::StartNew()
  while (-not (Test-Path -LiteralPath (Join-Path $Directory 'Release'))) {
   if ($Clock.Elapsed.TotalSeconds -gt 45) {throw 'owned file holder deadline'}
   Start-Sleep -Milliseconds 20
  }
 } finally {$Stream.Dispose()}
 exit 0
}
try {
 Add-Type -Path $Interop
 $Constants=Join-Path (Split-Path $Interop) 'SolidWorks.Interop.swconst.dll'; Add-Type -Path $Constants
 Add-Type -Path $Assembly
 $Writer=[SolidWorksCapture].GetMethod('EmitOpenRecord',[Reflection.BindingFlags]'Static,NonPublic')
 if ($null -eq $Writer) {throw 'production telemetry writer missing'}
 [IO.File]::WriteAllText((Join-Path $Directory ('Ready'+$Producer)), 'ready')
 $Clock=[Diagnostics.Stopwatch]::StartNew()
 while (-not (Test-Path -LiteralPath (Join-Path $Directory 'Start'))) {
  if ($Clock.Elapsed.TotalSeconds -gt 15) {throw 'owned writer start deadline'}
  Start-Sleep -Milliseconds 20
 }
 $Payload=([string][char]0x03bb+[string][char]0x6f22)*512
 for ($Ordinal=0;$Ordinal -lt $Count;$Ordinal++) {
  $Line=(@{producer=$Producer;ordinal=$Ordinal;payload=$Payload}|ConvertTo-Json -Compress)+"`n"
  $Serialize=[Func[string]]{$Line}
  $Primary=$null
  if ($PrimaryFailure) {$Primary=[InvalidOperationException]::new('native fixture primary failure')}
  if ($PrimaryCleanupFailure) {
   $PrimaryFault=[InvalidOperationException]::new('native fixture primary failure')
   $CleanupFault=[InvalidOperationException]::new('owned fixture cleanup failure')
   $Primary=[AggregateException]::new('Open attempt and document cleanup both failed',[Exception[]]@($PrimaryFault,$CleanupFault))
  }
  $Cleanup=[Action]{
   [IO.File]::AppendAllText((Join-Path $Directory ('Cleanup'+$Producer)), 'closed')
   if ($CleanupFailure) {throw [InvalidOperationException]::new('owned fixture cleanup failure')}
  }
  $null=$Writer.Invoke($null,@($Directory,$Serialize,$Primary,$Cleanup))
 }
} catch {
 $Failure=$_.Exception
 $ExceptionChain=@()
 $Cursor=$Failure
 while ($null -ne $Cursor) {
  $ExceptionChain+=@{type=$Cursor.GetType().FullName;message=$Cursor.Message}
  $Cursor=$Cursor.InnerException
 }
 while ($null -ne $Failure.InnerException -and -not ($Failure -is [AggregateException])) {$Failure=$Failure.InnerException}
 $InnerTypes=@()
 $InnerMessages=@()
 $FlattenedTypes=@()
 $FlattenedMessages=@()
 if ($Failure -is [AggregateException]) {
  $InnerTypes=@($Failure.InnerExceptions|ForEach-Object {$_.GetType().FullName})
  $InnerMessages=@($Failure.InnerExceptions|ForEach-Object {$_.Message})
  $FlattenedTypes=@($Failure.Flatten().InnerExceptions|ForEach-Object {$_.GetType().FullName})
  $FlattenedMessages=@($Failure.Flatten().InnerExceptions|ForEach-Object {$_.Message})
 }
 [IO.File]::WriteAllText((Join-Path $Directory ('Failure'+$Producer+'.json')),(@{type=$Failure.GetType().FullName;message=$Failure.Message;inner_types=$InnerTypes;inner_messages=$InnerMessages;flattened_types=$FlattenedTypes;flattened_messages=$FlattenedMessages;exception_chain=$ExceptionChain}|ConvertTo-Json -Compress))
 throw
}
