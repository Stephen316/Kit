# SPDX-License-Identifier: MIT
param([string]$Repository, [string]$InteropAssembly, [string]$Destination)
$ErrorActionPreference='Stop'
$Catalogue=Join-Path $Repository 're/automation/CaptureTools/Catalogue/SolidWorks'
$Web=Join-Path ([Runtime.InteropServices.RuntimeEnvironment]::GetRuntimeDirectory()) 'System.Web.Extensions.dll'
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
[ComVisible(true)] public class KitRotMarker {
    [DllImport("ole32.dll")] static extern int GetRunningObjectTable(int reserved,out IRunningObjectTable table);
    [DllImport("ole32.dll",CharSet=CharSet.Unicode)] static extern int CreateItemMoniker(string separator,string item,out IMoniker moniker);
    public static Action Register() {
        IRunningObjectTable table; IMoniker moniker;
        Marshal.ThrowExceptionForHR(GetRunningObjectTable(0,out table));
        Marshal.ThrowExceptionForHR(CreateItemMoniker(null,"KitAttachmentDiagnosticProbe",out moniker));
        int cookie=table.Register(1,new KitRotMarker(),moniker);
        Marshal.ReleaseComObject(moniker);
        return delegate { table.Revoke(cookie); Marshal.ReleaseComObject(table); };
    }
}
'@
$Revoke=[KitRotMarker]::Register()
Add-Type -Path (Join-Path $Catalogue 'AttachDiagnostics.cs') -ReferencedAssemblies @('System.Core.dll',$Web)
$Release=[AttachDiagnostics].GetMethod('ReleaseRot',[Reflection.BindingFlags]'Static,NonPublic')
$ReleaseErrors=[Collections.Generic.List[object]]::new()
$ReleaseArgs=[object[]]::new(2)
$ReleaseArgs[0]=[object]::new()
$ReleaseArgs[1]=$ReleaseErrors
$Release.Invoke($null,$ReleaseArgs)
if ($ReleaseErrors.Count -ne 1 -or $ReleaseErrors[0].error_type -ne 'ArgumentException') { throw 'ROT release failure evidence missing' }
Add-Type -Path $InteropAssembly
$Programs=@(Get-ChildItem (Join-Path $Catalogue 'Programs') -Filter '*.cs' -Recurse | ForEach-Object FullName)
Add-Type -Path (@((Join-Path $Catalogue '../../SolidWorksAuthoring/SolidWorksCapture.cs'),(Join-Path $Catalogue 'ConfiguredCapture.cs'),(Join-Path $Catalogue 'SolidOwner.cs'))+$Programs) -ReferencedAssemblies @($InteropAssembly,'System.Core.dll',$Web,'System.Numerics.dll')
$WindowScript=@'
Add-Type -AssemblyName System.Windows.Forms
$Window=[Windows.Forms.Form]::new()
$Window.Text='kit attach probe prompt'
$Window.Opacity=0
$Timer=[Windows.Forms.Timer]::new()
$Timer.Interval=30000
$Timer.add_Tick({$Window.Close()})
$Timer.Start()
[Windows.Forms.Application]::Run($Window)
'@
$Command=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($WindowScript))
$Start=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'powershell.exe'),('-NoProfile -NonInteractive -STA -EncodedCommand '+$Command))
$Start.UseShellExecute=$false
$Start.CreateNoWindow=$true
$Child=[Diagnostics.Process]::Start($Start)
try {
    $Deadline=[DateTime]::UtcNow.AddSeconds(10)
    do {
        $Child.Refresh()
        if ($Child.HasExited -or [DateTime]::UtcNow -gt $Deadline) { throw 'probe window unavailable' }
        Start-Sleep -Milliseconds 50
    } while ($Child.MainWindowHandle -eq [IntPtr]::Zero)
    $Watch=[AttachDiagnostics]::new($Child,(Join-Path $Destination 'Attach.jsonl'),'probe-nonce','second')
    try { [SolidOwner]::AttachOwned($Child,$Start.FileName,1,$Watch.Callback); throw 'unexpected attachment' }
    catch { if ($_.Exception.ToString() -notmatch 'owned_rot=') { throw } }
    $Rows=@(Get-Content (Join-Path $Destination 'Attach.jsonl') | ForEach-Object { $_ | ConvertFrom-Json })
    if ($Rows[0].state -ne 'start' -or $Rows[-1].state -ne 'failed' -or $Rows[-1].owned_rot -le 0 -or $Rows[-1].process_exited) { throw 'live missing ROT evidence lost' }
    if ($Rows[-1].pid -ne $Child.Id -or $Rows[-1].nonce -ne 'probe-nonce' -or $Rows[-1].memory.available_physical_bytes -le 0 -or $Rows[-1].memory.available_commit_bytes -le 0 -or $null -eq $Rows[-1].rot) { throw 'diagnostic binding or sample missing' }
    if ($Child.HasExited) { throw 'diagnostics changed process lifetime' }
    if (@($Rows[-1].windows.items | Where-Object title -eq 'kit attach probe prompt').Count -ne 1 -or $Rows[-1].owned_session -ne $Rows[-1].caller_session -or $Rows[-1].desktop.owned_thread_desktops.Count -eq 0) { throw 'prompt or desktop evidence missing' }
    if (@($Rows | Where-Object { $_.rot.status -eq 'complete' -and @($_.rot.names | Where-Object { $_ -match 'KitAttachmentDiagnosticProbe' }).Count -eq 1 }).Count -eq 0) { throw 'actual registered moniker absent from passive inventory' }
    $Broken=[AttachDiagnostics]::new($Child,(Join-Path $Destination 'absent/Attach.jsonl'),'probe','first')
    try { [SolidOwner]::AttachOwned($Child,$Start.FileName,1,$Broken.Callback); throw 'unexpected attachment' }
    catch { if ($_.Exception.ToString() -notmatch 'owned_rot=') { throw } }
    Write-Output 'live missing ROT and diagnostic failure preserve attachment failure'
} finally {
    $Revoke.Invoke()
    if (-not $Child.HasExited) { $Child.Kill(); $Child.WaitForExit() }
    $Child.Dispose()
}
