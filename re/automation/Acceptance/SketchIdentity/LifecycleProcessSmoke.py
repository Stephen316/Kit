import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--directory',required=True,type=Path);args=parser.parse_args()
    root=Path(__file__).resolve().parents[4];out=args.directory;out.mkdir(parents=True,exist_ok=True)
    source=out/'Input.SLDPRT';source.write_bytes(b'independently authored lifecycle protocol fixture')
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    manifest=out/'Manifest.json';manifest.write_text(json.dumps(dict(role='discovery',samples=[dict(role='discovery',recipe='P03',path=str(source.resolve()),sha256=digest)])))
    point1=dict(domain='point',id=[1,1]);point2=dict(domain='point',id=[1,2]);segment=dict(domain='segment',type=0,id=[2,1])
    identity=dict(schema='kit-sketch-identity/1',native_to_archive_bijection=False,native_acceptance='not_established',features=[{}],sketches=[dict(owner='fixture',points=[point1,point2],segments=[dict(entity=segment,endpoint_status='observed',start=point1,end=point2)],contours=[dict(segments=[segment])],archive_handle_correspondence='not_established')])
    control=dict(native_sha256=digest,body_count=1,volume_mm3=1.,center_of_mass_mm=[0.,0.,0.])
    report=dict(schema='kit-sketch-identity-observation/1',manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),process_id=7,native_to_archive_bijection=False,native_acceptance='not_established',healthy_control_before=control,healthy_control_after=control,results=[dict(source_sha256=digest,identity=identity)])
    (out/'SketchIdentity.json').write_text(json.dumps(report))
    owner=dict(pid=7,created=123,owned_process_exit_observed=True,forced_owned_cleanup=False,unrelated_processes_preserved=True,native_exit_code=0)
    native=dict(pid=7,initial_documents=0,background_control=True,normal_exit_requested=True,cleanup_errors=[])
    (out/'sketch-identity-native.json').write_text(json.dumps(native))
    startup=dict(max_attempts=1,attempts=[dict(attempt=1,ready=True,pid=7,created=123)])
    command=[sys.executable,'-B',str(Path(__file__).with_name('Verify.py')),'--output',str(out),'--manifest',str(manifest)]
    def invoke(own=owner,start=startup,expected=1):
        (out/'sketch-identity-owner.json').write_text(json.dumps(own));(out/'sketch-identity-startup.json').write_text(json.dumps(start))
        result=subprocess.run(command,capture_output=True,timeout=30)
        assert result.returncode==expected,(result.stdout,result.stderr)
        return result
    invoke(expected=0)
    missing=dict(owner);del missing['native_exit_code'];invoke(missing)
    invoke(dict(owner,native_exit_code=1));invoke(dict(owner,native_exit_code=False))
    invoke(start=dict(startup,max_attempts=3));invoke(start=dict(startup,attempts=startup['attempts']*2))
    invoke(start=dict(startup,attempts=[dict(startup['attempts'][0],forced_owned_cleanup=True)]))
    invoke(dict(owner,forced_owned_cleanup=True))
    script=out/'StartupFixture.ps1'
    helper=root/'re/automation/CaptureTools/Catalogue/SolidWorks/StartOwnedSolid.ps1'
    text=r'''
$ErrorActionPreference='Stop'
param_placeholder
Add-Type -TypeDefinition 'public static class SolidOwner { public static void CheckReady(System.Diagnostics.Process p, string path) { throw new System.InvalidOperationException("protocol readiness refusal"); } }'
. $Helper
$script:Calls=0
function Start-Process {
 param($FilePath,$WorkingDirectory,$WindowStyle,[switch]$PassThru)
 $script:Calls++
 Microsoft.PowerShell.Management\Start-Process -FilePath $FilePath -ArgumentList @('-NoProfile','-Command','Start-Sleep -Seconds 60') -WindowStyle Hidden -PassThru
}
$Executable=Get-Item -LiteralPath (Join-Path $PSHOME 'powershell.exe')
$Failed=$false
try { $null=Start-OwnedSolid -Executable $Executable -Destination $Output -Phase 'sketch-identity' } catch { $Failed=$true }
if (-not $Failed -or $script:Calls -ne 1) { throw 'startup did not stop after one failed readiness check' }
$Record=Get-Content -LiteralPath (Join-Path $Output 'sketch-identity-startup.json') -Raw|ConvertFrom-Json
if ($Record.max_attempts -ne 1 -or $Record.attempts.Count -ne 1 -or $Record.attempts[0].ready -ne $false -or $Record.attempts[0].forced_owned_cleanup -ne $true) { throw 'startup receipt did not preserve failed launch' }
Write-Output 'single_failed_startup_verified'
'''
    script.write_text('param([string]$Helper,[string]$Output)\n'+text.replace('param_placeholder',''))
    startup_out=out/'Startup';startup_out.mkdir()
    child=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script),'-Helper',str(helper),'-Output',str(startup_out)],capture_output=True,timeout=45)
    assert child.returncode==0,(child.stdout,child.stderr)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    proof=dict(status='passed',verifier_cases=8,startup_process_cases=1,real_native_launches=0,model_calls=0)
    (out/'LifecycleProof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))


if __name__=='__main__':main()
